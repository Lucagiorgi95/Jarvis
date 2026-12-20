"""Permission Gate (FR-SEC-001/002, T-303): regole nel codice, non nel prompt.

L0 libero · L1 libero (registrato in audit) · L2 conferma · L3 disattivato salvo
`security.l3_enabled` + PIN configurato, e allora conferma con PIN. Un turno che ha letto
contenuti non fidati alza L1 → L2 (CONTRACTS §6).
"""

from __future__ import annotations

import hmac
import re

from jarvis.core.config import SecuritySection
from jarvis.core.confirm import UNTRUSTED_NOTE
from jarvis.core.contracts import Decision, PermissionLevel, ToolCall, ToolContext, ToolSpec

L = PermissionLevel


class PolicyGate:
    def __init__(self, cfg: SecuritySection) -> None:
        self._cfg = cfg
        self._decisions: dict[str, tuple[ToolCall, Decision]] = {}

    async def check(self, call: ToolCall, spec: ToolSpec, ctx: ToolContext) -> Decision:
        decision = self._decide(spec, ctx)
        self._decisions[call.call_id] = (call, decision)  # letto dall'audit a fine chiamata
        return decision

    def _decide(self, spec: ToolSpec, ctx: ToolContext) -> Decision:
        level = spec.level
        if level is L.L1 and ctx.untrusted_in_turn:
            return Decision(verdict="confirm", level=L.L2, reason=UNTRUSTED_NOTE)
        if level <= L.L1:
            return Decision(verdict="allow", level=level)
        if level is L.L2:
            reason = UNTRUSTED_NOTE if ctx.untrusted_in_turn else "azione sensibile"
            return Decision(verdict="confirm", level=level, reason=reason)
        if not self._cfg.l3_enabled or self._cfg.pin is None:
            return Decision(verdict="deny", level=level, reason="azioni L3 disattivate")
        reason = UNTRUSTED_NOTE if ctx.untrusted_in_turn else "azione critica: serve il PIN"
        return Decision(verdict="confirm", level=level, reason=reason)

    def pop_decision(self, call_id: str) -> tuple[ToolCall, Decision] | None:
        return self._decisions.pop(call_id, None)

    def verify_pin(self, text: str) -> bool:
        """Il PIN detto o scritto nella risposta ("sì, 4 7 1 2") coincide con quello in config."""
        if self._cfg.pin is None:
            return False
        expected = _digits(self._cfg.pin.get_secret_value())
        return bool(expected) and hmac.compare_digest(_digits(text), expected)


def _digits(text: str) -> str:
    return re.sub(r"\D", "", text)
