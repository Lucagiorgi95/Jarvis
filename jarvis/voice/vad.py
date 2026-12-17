"""VAD Silero (ONNX incluso in openwakeword) ed endpointing della frase dell'utente."""

from __future__ import annotations

import asyncio
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from enum import StrEnum
from pathlib import Path
from typing import Any

import numpy as np
import structlog

from jarvis.core.bus import EventBus
from jarvis.core.contracts import FRAME_SAMPLES, SAMPLE_RATE, AudioClip, AudioFrame
from jarvis.core.contracts import VoiceActivityDetector as VADProtocol
from jarvis.core.events import SpeechEnded, SpeechStarted

log = structlog.get_logger(__name__)
FRAME_MS = FRAME_SAMPLES * 1000 // SAMPLE_RATE  # 80


def _bundled_silero() -> Path:
    import openwakeword  # noqa: PLC0415  (extra voice)

    return Path(openwakeword.__file__).parent / "resources" / "models" / "silero_vad.onnx"


class SileroVAD:
    """`VoiceActivityDetector` Silero v4: stato LSTM interno, frame divisi in blocchi da 640."""

    def __init__(self, model_path: Path | None = None, chunk: int = 640) -> None:
        import onnxruntime as ort  # noqa: PLC0415  (extra voice)

        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 1
        opts.inter_op_num_threads = 1
        self._session: Any = ort.InferenceSession(
            str(model_path or _bundled_silero()), opts, providers=["CPUExecutionProvider"]
        )
        self._chunk = chunk
        self._sr = np.array(SAMPLE_RATE, dtype=np.int64)
        self._h: np.ndarray = np.zeros((2, 1, 64), dtype=np.float32)
        self._c: np.ndarray = np.zeros((2, 1, 64), dtype=np.float32)

    def speech_prob(self, frame: AudioFrame) -> float:
        audio = np.frombuffer(frame.pcm, dtype=np.int16).astype(np.float32) / 32768.0
        best = 0.0
        for i in range(0, audio.size, self._chunk):
            out, self._h, self._c = self._session.run(
                None,
                {
                    "input": audio[None, i : i + self._chunk],
                    "sr": self._sr,
                    "h": self._h,
                    "c": self._c,
                },
            )
            best = max(best, float(out[0][0]))
        return best

    def reset(self) -> None:
        self._h = np.zeros((2, 1, 64), dtype=np.float32)
        self._c = np.zeros((2, 1, 64), dtype=np.float32)


class EndpointState(StrEnum):
    IDLE = "idle"  # non armato: i frame vengono ignorati
    WAITING = "waiting"  # armato, in attesa che l'utente parli
    SPEECH = "speech"
    ENDED = "ended"  # frase completa: SpeechEnded pubblicato
    TIMEOUT = "timeout"  # armato ma nessuno ha parlato


class Endpointer:
    """Dalla wake word (o dalla finestra di follow-up) alla clip della frase dell'utente."""

    def __init__(
        self,
        vad: VADProtocol,
        bus: EventBus,
        *,
        threshold: float = 0.5,
        silence_ms: int = 700,
        max_utterance_s: float = 15.0,
        no_speech_timeout_s: float = 5.0,
        start_frames: int = 2,
        lead_frames: int = 4,
        tail_ms: int = 240,
    ) -> None:
        self._vad = vad
        self._bus = bus
        self._on = threshold
        self._off = max(0.05, threshold - 0.15)  # isteresi: si resta "in parlato" più facilmente
        self._silence_frames = max(1, silence_ms // FRAME_MS)
        self._max_frames = int(max_utterance_s * 1000 // FRAME_MS)
        self._timeout_frames = int(no_speech_timeout_s * 1000 // FRAME_MS)
        self._default_timeout_frames = self._timeout_frames
        self._start_frames = start_frames
        self._tail_frames = max(1, tail_ms // FRAME_MS)
        self._lead: deque[AudioFrame] = deque(maxlen=lead_frames)
        self._speech: list[AudioFrame] = []
        self.state = EndpointState.IDLE
        self._waited = self._run = self._silence = 0
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="vad")

    def arm(
        self, preroll: list[AudioFrame] | None = None, *, timeout_s: float | None = None
    ) -> None:
        """Inizia ad ascoltare; `preroll` = frame già arrivati; `timeout_s` sostituisce il
        timeout senza parlato (es. finestra di follow-up più corta)."""
        if timeout_s is not None:
            self._timeout_frames = int(timeout_s * 1000 // FRAME_MS)
        else:
            self._timeout_frames = self._default_timeout_frames
        self._vad.reset()
        self._lead.clear()
        self._lead.extend(preroll or [])
        self._speech = []
        self._waited = self._run = self._silence = 0
        self.state = EndpointState.WAITING

    def disarm(self) -> None:
        self.state = EndpointState.IDLE

    async def feed(self, frame: AudioFrame) -> EndpointState:
        if self.state not in (EndpointState.WAITING, EndpointState.SPEECH):
            return self.state
        loop = asyncio.get_running_loop()
        prob = await loop.run_in_executor(self._executor, self._vad.speech_prob, frame)
        if self.state is EndpointState.WAITING:
            self._wait_step(frame, prob)
        else:
            self._speech_step(frame, prob)
        return self.state

    def _wait_step(self, frame: AudioFrame, prob: float) -> None:
        self._lead.append(frame)
        self._waited += 1
        self._run = self._run + 1 if prob >= self._on else 0
        if self._run >= self._start_frames:
            self._speech = list(self._lead)
            self.state = EndpointState.SPEECH
            self._bus.publish(SpeechStarted())
        elif self._waited >= self._timeout_frames:
            self.state = EndpointState.TIMEOUT
            log.info("endpoint_timeout", waited_s=self._waited * FRAME_MS / 1000)

    def _speech_step(self, frame: AudioFrame, prob: float) -> None:
        self._speech.append(frame)
        self._silence = self._silence + 1 if prob < self._off else 0
        too_long = len(self._speech) >= self._max_frames
        if self._silence >= self._silence_frames or too_long:
            keep = len(self._speech) - max(0, self._silence - self._tail_frames)
            clip = AudioClip(pcm=b"".join(f.pcm for f in self._speech[:keep]))
            self.state = EndpointState.ENDED
            log.info("endpoint_done", duration_s=round(clip.duration_s, 2), cut=too_long)
            self._bus.publish(SpeechEnded(clip=clip))

    def close(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)
