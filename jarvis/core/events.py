"""Eventi dell'EventBus (CONTRACTS.md §3). Immutabili, serializzabili in JSON."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal
from uuid import UUID, uuid4

from pydantic import Field

from jarvis.core.contracts import AudioClip, Frozen, PermissionLevel, ToolResult
from jarvis.core.states import AssistantState

Priority = Literal["info", "warn", "urgent"]


class Event(Frozen):
    """Base: `turn_id` collega tutti gli eventi di un turno (latenze e log)."""

    id: UUID = Field(default_factory=uuid4)
    ts: datetime = Field(default_factory=lambda: datetime.now(UTC))
    turn_id: UUID | None = None


class WakeWordDetected(Event):
    """La wake word è stata riconosciuta."""

    score: float


class SpeechStarted(Event):
    """Il VAD ha rilevato l'inizio del parlato."""


class SpeechEnded(Event):
    """Fine del parlato: `clip` contiene la frase dell'utente."""

    clip: AudioClip


class TranscriptReady(Event):
    """Trascrizione della frase dell'utente."""

    text: str
    language: str = "it"
    confidence: float = 1.0


class UserTextInput(Event):
    """Testo scritto dall'utente (CLI o HUD)."""

    text: str
    source: Literal["cli", "hud"]


class StateChanged(Event):
    """L'Orchestrator ha cambiato stato."""

    old: AssistantState
    new: AssistantState


class AssistantTextDelta(Event):
    """Frammento di risposta in streaming."""

    text: str


class AssistantMessage(Event):
    """Risposta completa; `spoken_text` è la versione per la voce."""

    text: str
    spoken_text: str


class ToolCallRequested(Event):
    """Il modello chiede di eseguire uno strumento."""

    call_id: str
    tool: str
    args: dict[str, Any] = Field(default_factory=dict)


class ConfirmationRequired(Event):
    """Il Permission Gate chiede conferma all'utente."""

    call_id: str
    summary: str
    level: PermissionLevel


class ConfirmationResolved(Event):
    """L'utente ha risposto a una richiesta di conferma."""

    call_id: str
    approved: bool
    via: Literal["voice", "hud", "cli"]


class ToolCallCompleted(Event):
    """Uno strumento ha terminato (con successo o errore)."""

    call_id: str
    result: ToolResult


class SpeakRequest(Event):
    """Richiesta di pronunciare un testo fuori dal turno (avvisi, promemoria)."""

    text: str
    priority: Priority = "info"


class PlaybackStarted(Event):
    """È iniziata la riproduzione audio."""


class PlaybackFinished(Event):
    """La riproduzione audio è terminata (o è stata fermata)."""


class BargeIn(Event):
    """L'utente ha parlato sopra Jarvis."""


class CancelRequested(Event):
    """Annullamento ("stop", "basta", pulsante HUD)."""

    reason: str = ""


class AudioLevel(Event):
    """Intensità dell'audio per l'HUD (0–1, ~12 al secondo): mai il contenuto."""

    source: Literal["mic", "speaker"]
    level: float = Field(ge=0, le=1)


class PrivacyChanged(Event):
    """Modalità privata attivata o disattivata: microfono spento (FR-SEC-008)."""

    on: bool


class ListenRequested(Event):
    """Push-to-talk: ascolta subito, come dopo la wake word (FR-VOC-010)."""


class ProactiveNotice(Event):
    """Avviso proattivo dello scheduler."""

    title: str
    body: str
    priority: Priority = "info"


class ErrorOccurred(Event):
    """Un modulo ha avuto un errore; `recoverable=False` riporta l'assistente a IDLE."""

    module: str
    message: str
    recoverable: bool = True


EVENT_TYPES: dict[str, type[Event]] = {cls.__name__: cls for cls in Event.__subclasses__()}
