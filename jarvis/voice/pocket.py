"""TTS Pocket TTS (Kyutai, CPU): voce italiana naturale, audio in streaming (ADR-013)."""

from __future__ import annotations

import asyncio
import threading
import time
from collections.abc import AsyncIterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import structlog

from jarvis.core.contracts import AudioClip
from jarvis.core.errors import ConfigError, ExternalServiceError

log = structlog.get_logger(__name__)
MODEL = "italian_24l"
LEAD_FRAMES = 3  # 240 ms prima di partire: assorbe i rallentamenti della CPU


class PocketTTS:
    """`TTSEngine`: più clip brevi per testo, man mano che la sintesi avanza."""

    def __init__(self, model_dir: Path, *, threads: int = 2) -> None:
        missing = [
            f for f in ("model.safetensors", "tokenizer.json") if not (model_dir / f).exists()
        ]
        if missing:
            raise ConfigError(
                f"Pocket TTS incompleto ({', '.join(missing)}): esegui scripts/setup_models.py",
                key="voice.tts.engine",
            )
        import torch  # noqa: PLC0415  (extra voice)
        from pocket_tts import TTSModel  # noqa: PLC0415

        start = time.monotonic()
        torch.set_num_threads(threads)
        self._dir = model_dir
        self._model: Any = TTSModel.load_model(config=_local_config(model_dir), quantize=True)
        self._voices: dict[str, Any] = {}
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="tts")
        log.info("tts_loaded", load_s=round(time.monotonic() - start, 1))

    def warm_up(self, voice: str) -> None:
        """Carica la voce e fa una prima sintesi (bloccante)."""
        for _ in self._model.generate_audio_stream(self._voice(voice), "Buongiorno, Signore."):
            pass

    def _voice(self, name: str) -> Any:
        if name not in self._voices:
            path = self._dir / f"{name}.safetensors"
            if not path.exists():
                raise ConfigError(f"voce '{name}' assente in {self._dir}", key="voice.tts.voice")
            self._voices[name] = self._model.get_state_for_audio_prompt(path)
        return self._voices[name]

    async def synthesize(self, text: str, *, voice: str) -> AsyncIterator[AudioClip]:
        """Chi smette di ascoltare (barge-in) ferma anche la sintesi in corso."""
        loop = asyncio.get_running_loop()
        queue: asyncio.Queue[bytes | Exception | None] = asyncio.Queue()
        stop = threading.Event()

        def work() -> None:
            end: Exception | None = None
            try:
                stream = self._model.generate_audio_stream(self._voice(voice), text, stop=stop)
                for frame in stream:
                    pcm = (np.clip(frame.numpy().squeeze(), -1, 1) * 32767).astype(np.int16)
                    loop.call_soon_threadsafe(queue.put_nowait, pcm.tobytes())
            except Exception as exc:  # passa a chi ascolta, nel suo thread
                end = exc
            loop.call_soon_threadsafe(queue.put_nowait, end)

        self._executor.submit(work)
        lead: list[bytes] | None = []
        try:
            while isinstance(item := await queue.get(), bytes):
                if lead is None:
                    yield self._clip(item)
                    continue
                lead.append(item)
                if len(lead) == LEAD_FRAMES:
                    yield self._clip(b"".join(lead))
                    lead = None
            if item is not None:
                raise ExternalServiceError(f"TTS fallito: {item}", service="tts") from item
            if lead:
                yield self._clip(b"".join(lead))
        finally:
            stop.set()

    def _clip(self, pcm: bytes) -> AudioClip:
        return AudioClip(pcm=pcm, sample_rate=int(self._model.sample_rate))

    def close(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)


def _local_config(model_dir: Path) -> Path:
    """Configurazione del pacchetto con i percorsi locali: nessun accesso alla rete."""
    import pocket_tts  # noqa: PLC0415
    import yaml  # noqa: PLC0415

    source = Path(pocket_tts.__file__).parent / "config" / f"{MODEL}.yaml"
    config = yaml.safe_load(source.read_text(encoding="utf-8"))
    config["weights_path"] = str((model_dir / "model.safetensors").resolve())
    config["weights_path_without_voice_cloning"] = config["weights_path"]
    tokenizer = str((model_dir / "tokenizer.json").resolve())
    config["flow_lm"]["lookup_table"]["tokenizer_path"] = tokenizer
    target = model_dir / "local.yaml"
    target.write_text(yaml.safe_dump(config, allow_unicode=True), encoding="utf-8")
    return target
