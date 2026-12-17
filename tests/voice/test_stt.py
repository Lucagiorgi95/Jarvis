"""STT: vocabolario personale, worker, Parakeet reale sulle frasi sintetiche (T-204)."""

from __future__ import annotations

import asyncio
import time
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")

from bench.audio_utils import load_16k, normalize  # noqa: E402
from jarvis.core.bus import EventBus  # noqa: E402
from jarvis.core.contracts import AudioClip, Transcript  # noqa: E402
from jarvis.core.errors import ConfigError, ExternalServiceError  # noqa: E402
from jarvis.core.events import ErrorOccurred, Event, SpeechEnded, TranscriptReady  # noqa: E402
from jarvis.voice.stt import ParakeetSTT, SttWorker, local_snapshot  # noqa: E402
from jarvis.voice.vocabulary import apply_vocabulary  # noqa: E402

VOCAB = ["Giulia Bianchi", "soggiorno", "Jarvis"]


@pytest.mark.parametrize(
    ("heard", "expected"),
    [
        (
            "Ricordami di chiamare Giulia Bianki domani.",
            "Ricordami di chiamare Giulia Bianchi domani.",
        ),
        ("Accendi la luce del sogiorno.", "Accendi la luce del soggiorno."),
        ("Ehi Jarviss, che ore sono?", "Ehi Jarvis, che ore sono?"),
        ("Chiama Giulio.", "Chiama Giulio."),  # simile ma sotto soglia: invariato
        ("Che tempo fa?", "Che tempo fa?"),
    ],
)
def test_vocabulary_correction(heard: str, expected: str) -> None:
    assert apply_vocabulary(heard, VOCAB) == expected


def test_missing_snapshot_is_config_error(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="setup_models"):
        local_snapshot(tmp_path, "org/model")


class FakeEngine:
    def __init__(self, text: str = "che ore sono", fail: bool = False) -> None:
        self.text, self.fail = text, fail

    async def transcribe(
        self, clip: AudioClip, *, language: str = "it", hint: str | None = None
    ) -> Transcript:
        if self.fail:
            raise ExternalServiceError("onnx esploso", service="stt")
        return Transcript(text=self.text)


async def worker_events(engine: FakeEngine) -> list[Event]:
    bus = EventBus()
    seen: list[Event] = []

    async def record(ev: Event) -> None:
        seen.append(ev)

    bus.subscribe(TranscriptReady, record)
    bus.subscribe(ErrorOccurred, record)
    worker = SttWorker(engine, bus)
    worker.start()
    bus.publish(SpeechEnded(clip=AudioClip(pcm=bytes(3200))))
    await asyncio.sleep(0.05)
    await worker.stop()
    await bus.close()
    return seen


async def test_worker_publishes_transcript() -> None:
    seen = await worker_events(FakeEngine())
    assert [e.text for e in seen if isinstance(e, TranscriptReady)] == ["che ore sono"]


async def test_worker_error_publishes_error_and_empty_transcript() -> None:
    seen = await worker_events(FakeEngine(fail=True))
    assert [type(e) for e in seen] == [ErrorOccurred, TranscriptReady]
    assert seen[1].text == ""  # type: ignore[attr-defined]


PHRASES = Path("bench/phrases_it.txt").read_text(encoding="utf-8").splitlines()
FILES = [
    (Path(f"bench/out/tts/kokoro_im_nicola_{i + 1:02d}.wav"), t) for i, t in enumerate(PHRASES)
]
HUB = Path("models/hf/hub")


@pytest.mark.slow
@pytest.mark.skipif(
    not all(p.exists() for p, _ in FILES) or not HUB.exists(),
    reason="servono bench/out/tts e il modello (scripts/setup_models.py)",
)
async def test_real_parakeet_wer_and_latency() -> None:
    import jiwer  # noqa: PLC0415

    stt = ParakeetSTT(
        "nemo-parakeet-tdt-0.6b-v3", local_snapshot(HUB, "istupakov/parakeet-tdt-0.6b-v3-onnx")
    )
    stt.warm_up()
    refs, hyps, times = [], [], []
    for path, ref in FILES:
        clip = AudioClip(pcm=load_16k(path).tobytes())
        start = time.perf_counter()
        hyps.append(normalize((await stt.transcribe(clip)).text))
        times.append(time.perf_counter() - start)
        refs.append(normalize(ref))
    stt.close()
    wer = jiwer.wer(refs, hyps)
    print(f"WER {wer:.1%} · latenza media {sum(times) / len(times):.2f} s")
    assert wer <= 0.12
    assert sum(times) / len(times) <= 0.5
