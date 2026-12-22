"""Composizione della voce: motori reali (o finti) + microfono, altoparlante e worker."""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any

import structlog

from jarvis.core.bus import EventBus, Subscription
from jarvis.core.config import JarvisConfig
from jarvis.core.contracts import (
    AudioFrame,
    STTEngine,
    TTSEngine,
    VoiceActivityDetector,
    WakeWordDetector,
)
from jarvis.core.events import AudioLevel, PrivacyChanged
from jarvis.voice.audio_io import MicStream, Speaker
from jarvis.voice.clauses import ClauseSplitter
from jarvis.voice.normalize import normalize_it
from jarvis.voice.pipeline import VoicePipeline
from jarvis.voice.pocket import PocketTTS
from jarvis.voice.sounds import chime
from jarvis.voice.stt import SttWorker
from jarvis.voice.tts import AudioSink, KokoroTTS, SpeechWorker
from jarvis.voice.vad import Endpointer
from jarvis.voice.wake import WakeLoop

log = structlog.get_logger(__name__)


def tool_fillers(user_title: str) -> tuple[str, ...]:
    """Frasi dette quando la risposta tarda: mai un'azione dichiarata (linea rossa, T-300)."""
    return ("Un attimo.", f"Un momento, {user_title}.", "Vediamo.")


@dataclass
class VoiceEngines:
    wake: WakeWordDetector
    vad: VoiceActivityDetector
    stt: STTEngine
    tts: TTSEngine


def load_engines(cfg: JarvisConfig) -> VoiceEngines:
    """Carica i modelli (bloccante, ~10 s): chiamarla in un executor."""
    from jarvis.voice.stt import ParakeetSTT, local_snapshot  # noqa: PLC0415
    from jarvis.voice.vad import SileroVAD  # noqa: PLC0415
    from jarvis.voice.wake import OpenWakeWordDetector  # noqa: PLC0415

    v, models = cfg.voice, cfg.app.models_dir
    stt = ParakeetSTT(
        v.stt.model,
        local_snapshot(models / "hf" / "hub", v.stt.repo_id),
        vocabulary=v.stt.vocabulary,
        vocabulary_threshold=v.stt.vocabulary_threshold,
    )
    stt.warm_up()
    return VoiceEngines(OpenWakeWordDetector(v.wake_word), SileroVAD(), stt, load_tts(cfg))


def load_tts(cfg: JarvisConfig) -> TTSEngine:
    """Motore di `voice.tts.engine`, già riscaldato (bloccante)."""
    models, voice = cfg.app.models_dir, cfg.voice.tts.voice
    engine: PocketTTS | KokoroTTS = (
        PocketTTS(models / "pocket")
        if cfg.voice.tts.engine == "pocket"
        else KokoroTTS(models / "kokoro", lang=cfg.app.language)
    )
    engine.warm_up(voice)
    return engine


class VoiceRuntime:
    """Tutti i pezzi della voce, avviati e chiusi nell'ordine giusto."""

    def __init__(
        self,
        cfg: JarvisConfig,
        bus: EventBus,
        engines: VoiceEngines,
        *,
        frames: AsyncIterator[AudioFrame] | None = None,
        sink: AudioSink | None = None,
    ) -> None:
        v = cfg.voice
        self.engines = engines
        self.mic = MicStream(device=v.input_device) if frames is None else None
        self._bus = bus
        self._privacy_sub: Subscription | None = None
        self.speaker = (
            Speaker(
                device=v.output_device,
                on_level=lambda x: bus.publish(AudioLevel(source="speaker", level=x)),
            )
            if sink is None
            else None
        )
        out: Any = sink if sink is not None else self.speaker
        self.wake = WakeLoop(engines.wake, bus, threshold=v.wake_threshold)
        self.endpointer = Endpointer(
            engines.vad,
            bus,
            threshold=v.vad.threshold,
            silence_ms=v.vad.silence_ms,
            max_utterance_s=v.vad.max_utterance_s,
            no_speech_timeout_s=v.vad.no_speech_timeout_s,
        )
        self.stt = SttWorker(engines.stt, bus, language=cfg.app.language)
        self.speech = SpeechWorker(
            engines.tts,
            out,
            bus,
            voice=v.tts.voice,
            normalize=normalize_it,
            splitter=ClauseSplitter.whole_sentences() if v.tts.engine == "pocket" else None,
            fillers=tool_fillers(cfg.app.user_title),
        )
        rate = self.speaker.sample_rate if self.speaker is not None else 24_000
        source: AsyncIterator[AudioFrame] = frames if frames is not None else self.mic  # type: ignore[assignment]
        self.pipeline = VoicePipeline(
            bus,
            source,
            self.wake,
            self.endpointer,
            chime=lambda: out.play(chime(rate)),
            follow_up_s=v.follow_up_s,
        )

    async def start(self) -> None:
        if self.speaker is not None:
            await self.speaker.start()
        self.stt.start()
        self.speech.start()
        if self.mic is not None:
            await self.mic.start()
        self.pipeline.start()
        self._privacy_sub = self._bus.subscribe(PrivacyChanged, self._on_privacy, name="voice.mic")
        log.info("voice_started")

    async def _on_privacy(self, event: PrivacyChanged) -> None:
        """Modalità privata: il microfono si chiude davvero (Windows lo mostra spento)."""
        if self.mic is not None:
            await self.mic.stop()
            if not event.on:
                await self.mic.start()

    async def aclose(self) -> None:
        if self._privacy_sub is not None:
            await self._privacy_sub.unsubscribe()
        await self.pipeline.stop()
        if self.mic is not None:
            await self.mic.stop()
        await self.speech.aclose()
        await self.stt.stop()
        if self.speaker is not None:
            await self.speaker.aclose()
        self.wake.close()
        self.endpointer.close()
        for engine in (self.engines.stt, self.engines.tts):
            close = getattr(engine, "close", None)
            if callable(close):
                close()
