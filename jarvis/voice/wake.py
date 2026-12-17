"""Wake word: openWakeWord (modelli ONNX inclusi nel pacchetto) + loop con soglia e cooldown.

Il modello `hey_jarvis` è CC BY-NC-SA 4.0: solo uso personale (ADR-005).
"""

from __future__ import annotations

import asyncio
import time
import warnings
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import structlog

from jarvis.core.bus import EventBus
from jarvis.core.contracts import AudioFrame, WakeWordDetector
from jarvis.core.errors import ConfigError
from jarvis.core.events import WakeWordDetected

log = structlog.get_logger(__name__)


class OpenWakeWordDetector:
    """`WakeWordDetector` su openWakeWord 0.4 (CPU, ~1 ms per frame da 80 ms)."""

    def __init__(self, wake_word: str = "hey_jarvis") -> None:
        from openwakeword import Model, get_pretrained_model_paths  # noqa: PLC0415  (extra voice)

        paths = [p for p in get_pretrained_model_paths() if Path(p).stem.startswith(wake_word)]
        if not paths:
            raise ConfigError(f"wake word {wake_word!r} non disponibile", key="voice.wake_word")
        with warnings.catch_warnings():  # chiede CUDA anche dove non c'è: rumore all'avvio
            warnings.filterwarnings("ignore", message="Specified provider 'CUDA")
            self._model: Any = Model(wakeword_model_paths=paths[:1])

    def score(self, frame: AudioFrame) -> float:
        scores = self._model.predict(np.frombuffer(frame.pcm, dtype=np.int16))
        return float(max(scores.values()))

    def reset(self) -> None:
        self._model.reset()


class WakeLoop:
    """Valuta ogni frame in un thread dedicato (ordine garantito); oltre soglia pubblica
    `WakeWordDetected`, poi ignora i punteggi per `cooldown_s` e azzera il detector.

    Il detector riceve TUTTI i frame, anche da inattivo: openWakeWord tiene ~1,3 s di
    feature che `reset()` non svuota; senza frame nuovi, alla riattivazione rivedrebbe la
    vecchia "Hey Jarvis" e scatterebbe di nuovo (falso barge-in misurato in T-208)."""

    def __init__(
        self,
        detector: WakeWordDetector,
        bus: EventBus,
        *,
        threshold: float = 0.4,
        cooldown_s: float = 2.0,
        on_detect: Callable[[float], None] | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._detector = detector
        self._bus = bus
        self._threshold = threshold
        self._cooldown_s = cooldown_s
        self._on_detect = on_detect
        self._clock = clock
        self._quiet_until = 0.0
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="wake")
        self.active = True  # False: frame ignorati (es. durante l'ascolto della frase)

    async def feed(self, frame: AudioFrame) -> bool:
        """True se il frame ha attivato la wake word."""
        loop = asyncio.get_running_loop()
        score = await loop.run_in_executor(self._executor, self._detector.score, frame)
        if not self.active or frame.ts < self._quiet_until or score < self._threshold:
            return False
        self._quiet_until = frame.ts + self._cooldown_s
        latency_ms = round((self._clock() - frame.ts) * 1000)
        log.info("wake_word_detected", score=round(score, 3), latency_ms=latency_ms)
        self._bus.publish(WakeWordDetected(score=score))
        if self._on_detect is not None:
            self._on_detect(score)
        self._executor.submit(self._detector.reset)  # dopo il segnale: non ne ritarda l'uscita
        return True

    def close(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)
