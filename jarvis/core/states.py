"""Stati dell'assistente e transizioni ammesse (CONTRACTS.md §4)."""

from __future__ import annotations

from enum import StrEnum

from jarvis.core.errors import ContractViolation


class AssistantState(StrEnum):
    """Stato globale dell'assistente, posseduto dall'Orchestrator."""

    IDLE = "idle"
    LISTENING = "listening"
    TRANSCRIBING = "transcribing"
    THINKING = "thinking"
    ACTING = "acting"
    AWAITING_CONFIRMATION = "awaiting_confirmation"
    SPEAKING = "speaking"
    FOLLOW_UP = "follow_up"


S = AssistantState

# IDLE → THINKING: testo da CLI/HUD. IDLE → SPEAKING: avviso proattivo.
# THINKING → IDLE: risposta solo testuale (nessuna sintesi vocale).
TRANSITIONS: dict[AssistantState, frozenset[AssistantState]] = {
    S.IDLE: frozenset({S.LISTENING, S.THINKING, S.SPEAKING}),
    S.LISTENING: frozenset({S.TRANSCRIBING}),
    S.TRANSCRIBING: frozenset({S.THINKING}),
    S.THINKING: frozenset({S.ACTING, S.SPEAKING}),
    S.ACTING: frozenset({S.THINKING, S.AWAITING_CONFIRMATION}),
    S.AWAITING_CONFIRMATION: frozenset({S.ACTING, S.THINKING}),
    S.SPEAKING: frozenset({S.FOLLOW_UP, S.LISTENING}),  # LISTENING = barge-in
    S.FOLLOW_UP: frozenset({S.LISTENING}),
}


def can_transition(old: AssistantState, new: AssistantState) -> bool:
    """Vero se `old → new` è ammessa. Verso IDLE si può andare sempre (fine, annullo, errore)."""
    return new is S.IDLE or new in TRANSITIONS[old]


def check_transition(old: AssistantState, new: AssistantState) -> None:
    """Come `can_transition`, ma solleva `ContractViolation` se la transizione è vietata."""
    if not can_transition(old, new):
        raise ContractViolation(f"transizione non ammessa: {old} → {new}")
