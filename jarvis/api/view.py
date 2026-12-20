"""Vista dell'assistente per l'HUD: riduce gli eventi del bus a uno stato serializzabile.

Chi si collega riceve `snapshot()` e poi i singoli eventi: ricaricare la pagina non perde
nulla. Vive solo in RAM e non contiene mai audio (FR-SEC-009).
"""

from __future__ import annotations

from collections import deque
from datetime import datetime
from typing import Any

from jarvis.core.events import (
    AssistantMessage,
    AssistantTextDelta,
    AudioLevel,
    BargeIn,
    ConfirmationRequired,
    ConfirmationResolved,
    ErrorOccurred,
    Event,
    PlaybackStarted,
    PrivacyChanged,
    ProactiveNotice,
    SpeakRequest,
    StateChanged,
    ToolCallCompleted,
    ToolCallRequested,
    TranscriptReady,
    UserTextInput,
)
from jarvis.core.logging import redact_value
from jarvis.core.states import AssistantState

# Elenco esplicito: un evento nuovo non arriva al browser per sbaglio (SpeechEnded ha l'audio)
PUBLIC_EVENTS: tuple[type[Event], ...] = (
    AssistantMessage,
    AssistantTextDelta,
    AudioLevel,
    BargeIn,
    ConfirmationRequired,
    ConfirmationResolved,
    ErrorOccurred,
    PlaybackStarted,
    PrivacyChanged,
    ProactiveNotice,
    SpeakRequest,
    StateChanged,
    ToolCallCompleted,
    ToolCallRequested,
    TranscriptReady,
    UserTextInput,
)
MAX_ENTRIES = 200
MAX_TOOLS = 40
MAX_RESULT_CHARS = 600


def to_wire(event: Event) -> dict[str, Any]:
    """Evento → JSON per il browser: argomenti sensibili oscurati, risultati accorciati."""
    data = event.model_dump(mode="json", exclude={"id"})
    if isinstance(event, ToolCallRequested):
        data["args"] = {k: redact_value(k, v) for k, v in data["args"].items()}
    elif isinstance(event, ToolCallCompleted):
        result = event.result
        data["result"] = {
            "ok": result.ok,
            "content": result.content[:MAX_RESULT_CHARS],
            "error": result.error,
            "untrusted": result.untrusted,
        }
    return {"type": "event", "event": type(event).__name__, "data": data}


class HudView:
    def __init__(self, meta: dict[str, Any], *, confirm_timeout_s: float) -> None:
        self.meta = meta
        self._confirm_timeout_s = confirm_timeout_s
        self.state = AssistantState.IDLE
        self.private = False
        self.loading: str | None = None  # avvio in corso: niente comandi
        self._entries: deque[dict[str, Any]] = deque(maxlen=MAX_ENTRIES)
        self._tools: deque[dict[str, Any]] = deque(maxlen=MAX_TOOLS)
        self._confirmation: dict[str, Any] | None = None
        self._partial = ""
        self._started: datetime | None = None
        self.latency: dict[str, int] = {}

    def snapshot(self) -> dict[str, Any]:
        return {
            "type": "snapshot",
            "state": self.state.value,
            "private": self.private,
            "loading": self.loading,
            "meta": self.meta,
            "entries": list(self._entries),
            "partial": self._partial,
            "tools": list(self._tools),
            "confirmation": self._confirmation,
            "latency": self.latency,
        }

    def apply(self, event: Event) -> dict[str, Any] | None:
        """Aggiorna la vista; restituisce il messaggio da inviare (None = evento non pubblico)."""
        if not isinstance(event, PUBLIC_EVENTS):
            return None
        asked = self._confirmation
        if isinstance(event, SpeakRequest) and asked and event.text == asked["summary"]:
            return None  # domanda di conferma: è già nel riquadro dedicato
        wire = to_wire(event)
        self._reduce(event, wire["data"])
        if isinstance(event, ConfirmationRequired):
            wire["data"]["timeout_s"] = self._confirm_timeout_s
        if isinstance(event, AssistantTextDelta | PlaybackStarted):
            wire["latency"] = self.latency
        return wire

    def _reduce(self, event: Event, data: dict[str, Any]) -> None:  # noqa: PLR0912
        match event:
            case StateChanged():
                self.state = event.new
            case PrivacyChanged():
                self.private = event.on
            case UserTextInput() | TranscriptReady():
                if event.text.strip():
                    self._started, self.latency, self._partial = event.ts, {}, ""
                    self._add("user", event.text, event)
            case AssistantTextDelta():
                self._partial += event.text
                self._measure("text_ms", event)
            case AssistantMessage():
                self._partial = ""
                if event.text.strip():
                    self._add("assistant", event.text, event)
            case PlaybackStarted():
                self._measure("audio_ms", event)
            case SpeakRequest():
                self._add("notice", event.text, event)
            case ProactiveNotice():
                self._add("notice", f"{event.title}: {event.body}", event)
            case ErrorOccurred():
                self._add("error", event.message, event)
            case ToolCallRequested():
                self._tools.append(
                    {k: data[k] for k in ("call_id", "tool", "args", "ts")} | {"result": None}
                )
            case ToolCallCompleted():
                for item in self._tools:
                    if item["call_id"] == event.call_id:
                        item["result"] = data["result"]
            case ConfirmationRequired():
                self._confirmation = data | {"timeout_s": self._confirm_timeout_s}
            case ConfirmationResolved():
                self._confirmation = None
            case _:
                pass
        # scaduta o annullata: nessun ConfirmationResolved, ma lo stato cambia
        if isinstance(event, StateChanged) and event.old is AssistantState.AWAITING_CONFIRMATION:
            self._confirmation = None

    def _add(self, role: str, text: str, event: Event) -> None:
        self._entries.append(
            {"id": str(event.id), "role": role, "text": text, "ts": event.ts.isoformat()}
        )

    def _measure(self, key: str, event: Event) -> None:
        """Tempi del turno in corso: fine della domanda → primo testo / primo audio."""
        if self._started is not None and key not in self.latency:
            elapsed = round((event.ts - self._started).total_seconds() * 1000)
            self.latency = self.latency | {key: elapsed}
