"""Eventi: round-trip JSON e immutabilità (T-004)."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

import pytest
from pydantic import ValidationError

from jarvis.core.contracts import AudioClip, PermissionLevel, ToolResult
from jarvis.core.events import EVENT_TYPES, Event, SpeechEnded, StateChanged
from jarvis.core.states import AssistantState

SAMPLES: dict[str, dict[str, Any]] = {
    "WakeWordDetected": {"score": 0.91},
    "SpeechEnded": {"clip": AudioClip(pcm=bytes(range(256)) * 4)},
    "TranscriptReady": {"text": "che ore sono", "confidence": 0.8},
    "UserTextInput": {"text": "ciao", "source": "cli"},
    "StateChanged": {"old": AssistantState.IDLE, "new": AssistantState.THINKING},
    "AssistantTextDelta": {"text": "Buongiorno"},
    "AssistantMessage": {"text": "Sono le **9**.", "spoken_text": "Sono le nove."},
    "ToolCallRequested": {"call_id": "c1", "tool": "get_time", "args": {"tz": "Europe/Rome"}},
    "ConfirmationRequired": {
        "call_id": "c1",
        "summary": "Invio email",
        "level": PermissionLevel.L3,
    },
    "ConfirmationResolved": {"call_id": "c1", "approved": True, "via": "voice"},
    "ToolCallCompleted": {"call_id": "c1", "result": ToolResult(ok=True, content="09:00")},
    "SpeakRequest": {"text": "Promemoria", "priority": "warn"},
    "CancelRequested": {"reason": "stop"},
    "ProactiveNotice": {"title": "Meteo", "body": "Piove alle 18"},
    "AudioLevel": {"source": "mic", "level": 0.4},
    "PrivacyChanged": {"on": True},
    "ErrorOccurred": {"module": "voice", "message": "mic assente", "recoverable": False},
}


def test_all_events_have_a_sample() -> None:
    no_fields = {
        "SpeechStarted",
        "PlaybackStarted",
        "PlaybackFinished",
        "BargeIn",
        "ListenRequested",
    }
    assert set(EVENT_TYPES) == set(SAMPLES) | no_fields


@pytest.mark.parametrize("name", sorted(EVENT_TYPES))
def test_json_round_trip(name: str) -> None:
    cls = EVENT_TYPES[name]
    event = cls(turn_id=uuid4(), **SAMPLES.get(name, {}))
    assert cls.model_validate_json(event.model_dump_json()) == event


def test_audio_bytes_survive_json() -> None:
    clip = AudioClip(pcm=b"\x00\xff\x10\x80")
    back = SpeechEnded.model_validate_json(SpeechEnded(clip=clip).model_dump_json())
    assert back.clip.pcm == clip.pcm


def test_events_are_immutable() -> None:
    event = StateChanged(old=AssistantState.IDLE, new=AssistantState.LISTENING)
    with pytest.raises(ValidationError):
        event.new = AssistantState.SPEAKING  # type: ignore[misc]


def test_unknown_fields_rejected() -> None:
    with pytest.raises(ValidationError):
        StateChanged(old="idle", new="listening", extra_field=1)  # type: ignore[call-arg]


def test_ids_and_timestamps_are_unique() -> None:
    a, b = Event(), Event()
    assert a.id != b.id
    assert a.ts.tzinfo is not None
