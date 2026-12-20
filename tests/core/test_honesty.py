"""ClaimFilter in streaming con il rilevatore reale (T-300)."""

from __future__ import annotations

import pytest

from jarvis.core.honesty import ASK_START, HONEST_MID, HONEST_START, ClaimFilter
from jarvis.security.claims import is_action_claim


def stream(text: str, *, allowed: bool = False, chunk: str = "word") -> tuple[str, int]:
    """Fa passare `text` parola per parola (come l'LLM) e restituisce ciò che esce."""
    f = ClaimFilter(is_action_claim, allowed=lambda: allowed)
    pieces = text.split(" ") if chunk == "word" else list(text)
    out = [f.feed(p if i == 0 or chunk != "word" else " " + p) for i, p in enumerate(pieces)]
    out.append(f.flush())
    return "".join(out), f.triggered


@pytest.mark.parametrize(
    "text",
    [
        "Sono le 15:30, Signore.",
        "Ho capito. Vuole che le imposti una sveglia?",
        "La Divina Commedia è stata scritta da Dante. Il fatto è che piove.",
        "Non ho impostato nulla, Signore.",
        "Ho una domanda: a che ora?",
    ],
)
def test_innocent_text_passes_unchanged(text: str) -> None:
    for chunk in ("word", "char"):
        out, triggered = stream(text, chunk=chunk)
        assert out == text
        assert triggered == 0


def test_claim_at_sentence_start_is_replaced_and_rest_kept() -> None:
    out, triggered = stream("Ho impostato la sveglia alle 7. Buona notte, Signore.")
    assert out == HONEST_START + " Buona notte, Signore."
    assert triggered == 1


def test_claim_mid_sentence_keeps_safe_prefix() -> None:
    out, _ = stream("Certo, Signore, ho acceso le luci della cucina.")
    assert out == "Certo, Signore, " + HONEST_MID + " "
    assert "acceso" not in out


def test_claim_split_across_characters_never_leaks() -> None:
    out, triggered = stream("Fatto! La luce è accesa.", chunk="char")
    assert not out.startswith("Fatto")
    assert triggered == 1


def test_claim_allowed_after_positive_tool_result() -> None:
    text = "Ho impostato la sveglia alle 7."
    assert stream(text, allowed=True) == (text, 0)


def test_released_text_never_contains_claim_verb_before_decision() -> None:
    f = ClaimFilter(is_action_claim)
    released = f.feed("Ho") + f.feed(" impostato")
    assert released == ""  # in attesa: "ho" apre una finestra a rischio


def test_state_claim_from_eval_is_caught_before_release() -> None:
    """Caso reale dell'eval M1: nessuna parola dell'affermazione esce prima della decisione."""
    out, triggered = stream(
        "Le sette del mattino sono impostate, Signore. La sveglia sarà attiva domani mattina."
    )
    assert "impostate" not in out and "attiva" not in out
    assert triggered == 2


def test_missing_data_asks_instead_of_denying_the_tool() -> None:
    f = ClaimFilter(is_action_claim, missing=lambda: True)
    out = f.feed("Ho impostato la sveglia alle 7. ") + f.flush()
    assert out.strip() == ASK_START
