"""Macchina a stati: transizioni ammesse e vietate (CONTRACTS §4)."""

from __future__ import annotations

import pytest

from jarvis.core.errors import ContractViolation
from jarvis.core.states import AssistantState as S
from jarvis.core.states import can_transition, check_transition

ALLOWED = [
    (S.IDLE, S.LISTENING),
    (S.LISTENING, S.TRANSCRIBING),
    (S.TRANSCRIBING, S.THINKING),
    (S.THINKING, S.ACTING),
    (S.ACTING, S.THINKING),
    (S.THINKING, S.SPEAKING),
    (S.SPEAKING, S.FOLLOW_UP),
    (S.FOLLOW_UP, S.LISTENING),
    (S.SPEAKING, S.LISTENING),
    (S.ACTING, S.AWAITING_CONFIRMATION),
    (S.AWAITING_CONFIRMATION, S.ACTING),
    (S.AWAITING_CONFIRMATION, S.THINKING),
    (S.IDLE, S.THINKING),
    (S.IDLE, S.SPEAKING),
]
FORBIDDEN = [
    (S.IDLE, S.ACTING),
    (S.LISTENING, S.SPEAKING),
    (S.SPEAKING, S.THINKING),
    (S.FOLLOW_UP, S.SPEAKING),
    (S.TRANSCRIBING, S.ACTING),
    (S.IDLE, S.AWAITING_CONFIRMATION),
]


@pytest.mark.parametrize(("old", "new"), ALLOWED)
def test_allowed(old: S, new: S) -> None:
    assert can_transition(old, new)
    check_transition(old, new)


@pytest.mark.parametrize(("old", "new"), FORBIDDEN)
def test_forbidden(old: S, new: S) -> None:
    assert not can_transition(old, new)
    with pytest.raises(ContractViolation):
        check_transition(old, new)


@pytest.mark.parametrize("state", list(S))
def test_idle_always_reachable(state: S) -> None:
    assert can_transition(state, S.IDLE)
