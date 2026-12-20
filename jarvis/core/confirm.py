"""Conferme delle azioni L2/L3 (FR-SEC-002, T-303).

Il ToolRouter chiede `request(call, spec, decision)`; qui si pubblica `ConfirmationRequired`
(+ `SpeakRequest` per la voce), si passa ad AWAITING_CONFIRMATION e si attende la risposta
dell'utente, che l'Orchestrator inoltra con `answer(testo, via)`. Una conferma vale solo per
la chiamata in attesa (call_id e argomenti); silenzio oltre il timeout = annullata.
"""

from __future__ import annotations

import asyncio
import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

import structlog

from jarvis.core.bus import EventBus
from jarvis.core.contracts import Decision, PermissionLevel, ToolCall, ToolSpec
from jarvis.core.events import ConfirmationRequired, ConfirmationResolved, SpeakRequest
from jarvis.core.states import AssistantState

log = structlog.get_logger(__name__)
Via = Literal["voice", "hud", "cli"]
_YES = frozenset({"sì", "si", "certo", "confermo", "conferma", "procedi", "vai", "ok", "okay"})
_YES_PHRASES = ("va bene", "d'accordo", "fallo pure", "sì grazie")
_NO = frozenset({"no", "negativo", "aspetta", "fermo", "annulla", "lascia"})


def parse_yes_no(text: str) -> bool | None:
    """True = sì, False = no, None = risposta non chiara (vale come no)."""
    clean = re.sub(r"[^\w\s']", " ", text.lower()).strip()
    words = [w for w in clean.split() if w not in {"jarvis", "ehi", "hey"}]
    if not words:
        return None
    if words[0] in _NO or "non" in words[:2]:
        return False
    if words[0] in _YES or any(clean.startswith(p) for p in _YES_PHRASES):
        return True
    return None


# Motivo di conferma del Gate quando il turno ha letto contenuti esterni: va detto all'utente,
# perché l'azione potrebbe essere stata chiesta dal contenuto e non da lui (UAT-6).
UNTRUSTED_NOTE = "Attenzione: ho appena letto contenuti esterni"


def summarize(call: ToolCall, spec: ToolSpec, level: PermissionLevel, reason: str = "") -> str:
    """Domanda di conferma leggibile e pronunciabile."""
    what = spec.description.strip().rstrip(".")
    what = what[:1].lower() + what[1:]
    values = ", ".join(str(v) for v in call.args.values())  # i nomi dei parametri non si dicono
    tail = (
        "Risponda sì seguito dal PIN, oppure no."
        if level >= PermissionLevel.L3
        else "Risponda sì o no."
    )
    note = f"{UNTRUSTED_NOTE}. " if reason == UNTRUSTED_NOTE else ""
    return f"{note}Procedo? {what[:1].upper()}{what[1:]}{f': {values}' if values else ''}. {tail}"


@dataclass
class _Pending:
    call: ToolCall
    decision: Decision
    future: asyncio.Future[bool]


class ConfirmationDesk:
    def __init__(
        self,
        bus: EventBus,
        *,
        set_state: Callable[[AssistantState], None],
        timeout_s: float = 20.0,
        verify_pin: Callable[[str], bool] | None = None,
    ) -> None:
        self._bus = bus
        self._set_state = set_state
        self._timeout_s = timeout_s
        self._verify_pin = verify_pin
        self._pending: _Pending | None = None

    @property
    def pending(self) -> bool:
        return self._pending is not None

    async def request(self, call: ToolCall, spec: ToolSpec, decision: Decision) -> bool:
        if self._pending is not None:  # una conferma per volta
            return False
        future: asyncio.Future[bool] = asyncio.get_running_loop().create_future()
        self._pending = _Pending(call, decision, future)
        summary = summarize(call, spec, decision.level, decision.reason)
        self._bus.publish(
            ConfirmationRequired(call_id=call.call_id, summary=summary, level=decision.level)
        )
        self._bus.publish(SpeakRequest(text=summary))
        self._set_state(AssistantState.AWAITING_CONFIRMATION)
        try:
            return await asyncio.wait_for(future, self._timeout_s)
        except TimeoutError:
            log.info("confirmation_timeout", tool=call.tool, timeout_s=self._timeout_s)
            return False
        finally:
            self._pending = None
            self._set_state(AssistantState.ACTING)

    def answer(self, text: str, via: Via) -> bool:
        """Usa `text` come risposta alla conferma in attesa; False se non ce n'è una."""
        pending = self._pending
        if pending is None or pending.future.done():
            return False
        approved = parse_yes_no(text) is True and self._pin_ok(pending, text)
        self._settle(pending, approved, via)
        return True

    def resolve(self, call_id: str, approved: bool, pin: str = "", *, via: Via = "hud") -> bool:
        """Risposta con un pulsante, legata a una precisa chiamata: False se non è (più) quella
        in attesa o se il PIN è errato (la richiesta resta aperta: si può riprovare)."""
        pending = self._pending
        if pending is None or pending.future.done() or pending.call.call_id != call_id:
            return False
        if approved and not self._pin_ok(pending, pin):
            return False
        self._settle(pending, approved, via)
        return True

    def _pin_ok(self, pending: _Pending, text: str) -> bool:
        if pending.decision.level < PermissionLevel.L3:
            return True
        return self._verify_pin is not None and self._verify_pin(text)

    def _settle(self, pending: _Pending, approved: bool, via: Via) -> None:
        self._bus.publish(
            ConfirmationResolved(call_id=pending.call.call_id, approved=approved, via=via)
        )
        log.info("confirmation_answered", tool=pending.call.tool, approved=approved, via=via)
        pending.future.set_result(approved)
