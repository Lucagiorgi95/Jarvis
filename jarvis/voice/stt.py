"""STT: Parakeet TDT 0.6B v3 via onnx-asr su CPU (ADR-005), solo file locali.

Modello CC BY 4.0 (NVIDIA): attribuzione nel README del modulo.
"""

from __future__ import annotations

import asyncio
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import structlog

from jarvis.core.bus import EventBus, Subscription
from jarvis.core.contracts import SAMPLE_RATE, AudioClip, STTEngine, Transcript
from jarvis.core.errors import ConfigError, ExternalServiceError, JarvisError
from jarvis.core.events import ErrorOccurred, SpeechEnded, TranscriptReady
from jarvis.voice.vocabulary import apply_vocabulary

log = structlog.get_logger(__name__)


def local_snapshot(cache_dir: Path, repo_id: str) -> Path:
    """Cartella del modello nella cache HF, senza rete (`scripts/setup_models.py` la crea)."""
    root = cache_dir / f"models--{repo_id.replace('/', '--')}"
    try:
        commit = (root / "refs" / "main").read_text(encoding="utf-8").strip()
    except FileNotFoundError as exc:
        raise ConfigError(
            f"modello STT {repo_id} assente: esegui scripts/setup_models.py",
            key="voice.stt.repo_id",
        ) from exc
    return root / "snapshots" / commit


class ParakeetSTT:
    """`STTEngine` sincrono nel cuore, asincrono fuori: l'inferenza gira in un thread dedicato."""

    def __init__(
        self,
        model: str,
        snapshot: Path,
        *,
        vocabulary: list[str] | None = None,
        vocabulary_threshold: float = 0.85,
    ) -> None:
        import onnx_asr  # noqa: PLC0415  (extra voice)

        start = time.monotonic()
        self._model: Any = onnx_asr.load_model(model, snapshot, providers=["CPUExecutionProvider"])
        self._vocabulary = vocabulary or []
        self._threshold = vocabulary_threshold
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="stt")
        log.info("stt_loaded", model=model, load_s=round(time.monotonic() - start, 1))

    def warm_up(self) -> None:
        """La prima inferenza costa ~1 s in più: farla all'avvio, non sul primo comando."""
        self._recognize(np.zeros(SAMPLE_RATE, dtype=np.float32))

    def _recognize(self, audio: np.ndarray) -> str:
        return str(self._model.recognize(audio, sample_rate=SAMPLE_RATE)).strip()

    async def transcribe(
        self, clip: AudioClip, *, language: str = "it", hint: str | None = None
    ) -> Transcript:
        if clip.sample_rate != SAMPLE_RATE:
            raise ExternalServiceError(
                f"STT vuole {SAMPLE_RATE} Hz", service="stt", recoverable=False
            )
        audio = np.frombuffer(clip.pcm, dtype=np.int16).astype(np.float32) / 32768.0
        loop = asyncio.get_running_loop()
        try:
            text = await loop.run_in_executor(self._executor, self._recognize, audio)
        except Exception as exc:  # errori di onnxruntime: non devono fermare Jarvis
            raise ExternalServiceError(f"STT fallito: {exc}", service="stt") from exc
        text = apply_vocabulary(text, self._vocabulary, self._threshold)
        return Transcript(text=text, language=language)

    def close(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)


class SttWorker:
    """`SpeechEnded` → `TranscriptReady` (anche vuoto: chi ascolta sa che il turno è finito)."""

    def __init__(self, engine: STTEngine, bus: EventBus, *, language: str = "it") -> None:
        self._engine = engine
        self._bus = bus
        self._language = language
        self._sub: Subscription | None = None

    def start(self) -> None:
        self._sub = self._bus.subscribe(SpeechEnded, self._on_speech, name="voice.stt")

    async def stop(self) -> None:
        if self._sub is not None:
            await self._sub.unsubscribe()

    async def _on_speech(self, event: SpeechEnded) -> None:
        start = time.monotonic()
        try:
            result = await self._engine.transcribe(event.clip, language=self._language)
        except JarvisError as exc:
            log.error("stt_failed", error=str(exc))
            self._bus.publish(
                ErrorOccurred(
                    module="stt", message=str(exc), recoverable=True, turn_id=event.turn_id
                )
            )
            self._bus.publish(TranscriptReady(text="", turn_id=event.turn_id))
            return
        log.info(
            "stt_done",
            ms=round((time.monotonic() - start) * 1000),
            audio_s=round(event.clip.duration_s, 2),
            chars=len(result.text),
        )
        self._bus.publish(
            TranscriptReady(
                text=result.text,
                language=result.language,
                confidence=result.confidence,
                turn_id=event.turn_id,
            )
        )
