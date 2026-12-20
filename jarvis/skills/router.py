"""ToolRouter (T-302): quali strumenti offrire al modello ed esecuzione sicura delle chiamate.

Per ogni chiamata: strumento esistente → argomenti validi → Permission Gate → esecuzione con
timeout → al massimo un nuovo tentativo, solo se lo strumento è idempotente. Ogni esito
diventa un ToolResult leggibile dal modello: nessuna eccezione esce dal router.
"""

from __future__ import annotations

import asyncio
import re
from collections.abc import Awaitable, Callable

import structlog

from jarvis.core.contracts import (
    Decision,
    PermissionGate,
    PermissionLevel,
    Skill,
    ToolCall,
    ToolContext,
    ToolResult,
    ToolSpec,
)
from jarvis.core.errors import ExternalServiceError, JarvisError
from jarvis.core.grounding import has_number
from jarvis.skills.registry import SkillRegistry
from jarvis.skills.schema import args_errors

log = structlog.get_logger(__name__)
# Conferma all'utente (T-303): True = approvata. Senza, le azioni da confermare sono rifiutate.
Confirmer = Callable[[ToolCall, ToolSpec, Decision], Awaitable[bool]]
_WORD = re.compile(r"[^\W\d_]{3,}")  # 3 lettere: "ora", "ore"
_HOW_MUCH = "quant"  # quanto, quanti, quanta…
_STEM = 5  # "accendi"/"accende" → "accen": prefisso al posto di uno stemmer
_STOP = frozenset({
    "che", "chi", "per", "con", "non", "una", "uno", "del", "dei", "gli", "nel", "nei", "sul",
    "dal", "mio", "mia", "tuo", "tua", "suo", "sua", "poi", "già", "qui", "cui", "tra", "fra",
    "sta", "sto", "hai", "sai", "può", "più", "ciò", "ehi", "hey", "jarvis", "come", "cosa",
    "sono", "sei", "della", "delle", "dello", "degli", "quale", "quali", "quando", "dove",
    "anche", "ancora", "molto", "poco", "questo", "questa", "quello", "quella", "tutto", "tutti",
    "fare", "fammi", "dimmi", "puoi", "potresti", "vorrei", "voglio", "grazie", "favore",
    "prego", "ciao", "bene", "male", "sempre", "mai", "domani", "ieri",
})  # fmt: skip


def _stems(text: str) -> set[str]:
    return {w[:_STEM] for w in _WORD.findall(text.lower()) if w not in _STOP}


class ToolRouter:
    def __init__(
        self,
        registry: SkillRegistry,
        *,
        gate: PermissionGate | None = None,
        confirm: Confirmer | None = None,
        top_k: int = 8,
    ) -> None:
        self._registry = registry
        self._gate = gate
        self._confirm = confirm
        self._top_k = top_k
        self._vocab = {
            t.name: _stems(f"{t.name.replace('_', ' ')} {t.description}") for t in registry.tools()
        }

    def use_confirmer(self, confirm: Confirmer) -> None:
        """Collega le conferme (create dall'Orchestrator, dopo il router)."""
        self._confirm = confirm

    def tools_for(self, user_text: str) -> list[ToolSpec]:
        """Strumenti pertinenti alla richiesta (FR-TOOL-003), al massimo `top_k`, in ordine di
        registrazione. Nessuno pertinente → lista vuota: turno senza strumenti né passo di
        decisione (ADR-009), quindi le descrizioni devono contenere le parole d'uso."""
        words = _stems(user_text)
        if not has_number(user_text):  # "quanto dista la Luna?" non è un calcolo (T-306)
            words.discard(_HOW_MUCH)
        if not words:
            return []
        scored = [
            (len(words & self._vocab[t.name]), i, t) for i, t in enumerate(self._registry.tools())
        ]
        best = sorted((x for x in scored if x[0] > 0), key=lambda x: (-x[0], x[1]))[: self._top_k]
        return [t for _, _, t in sorted(best, key=lambda x: x[1])]

    async def execute(self, call: ToolCall, ctx: ToolContext) -> ToolResult:
        found = self._registry.get(call.tool)
        if found is None:
            return _fail(f"lo strumento '{call.tool}' non esiste")
        skill, spec = found
        if errors := args_errors(spec.parameters, call.args):
            return _fail("argomenti non validi: " + "; ".join(errors))
        if refusal := await self._authorize(call, spec, ctx):
            return _fail(refusal)
        return await self._run(skill, spec, call, ctx)

    async def _run(
        self, skill: Skill, spec: ToolSpec, call: ToolCall, ctx: ToolContext
    ) -> ToolResult:
        """Timeout per chiamata; un secondo tentativo solo se lo strumento è idempotente."""
        error = ""
        for attempt in range(1, (2 if spec.idempotent else 1) + 1):
            try:
                async with asyncio.timeout(spec.timeout_s):
                    return await skill.execute(call.tool, call.args, ctx)
            except TimeoutError:
                error = f"tempo scaduto dopo {spec.timeout_s:g} s"
            except ExternalServiceError as exc:
                error = str(exc)
                if not exc.recoverable:
                    break
            except JarvisError as exc:
                return _fail(str(exc))
            except Exception:  # bug di una skill: non deve far cadere il turno
                log.exception("tool_crashed", tool=call.tool)
                return _fail("errore interno dello strumento")
            log.warning("tool_attempt_failed", tool=call.tool, attempt=attempt, error=error)
        return _fail(error)

    async def _authorize(self, call: ToolCall, spec: ToolSpec, ctx: ToolContext) -> str | None:
        """None se si può eseguire, altrimenti il motivo del rifiuto (per il modello)."""
        if self._gate is None:  # senza Gate (prima di T-303): solo L0 e L1
            if spec.level <= PermissionLevel.L1:
                return None
            return "azione non consentita: richiede una conferma che non posso ancora chiedere"
        decision = await self._gate.check(call, spec, ctx)
        if decision.verdict == "allow":
            return None
        if decision.verdict == "confirm" and self._confirm is not None:
            if await self._confirm(call, spec, decision):
                return None
            return "l'utente ha risposto no (o non ha risposto): azione annullata, non eseguita"
        return f"azione non consentita: {decision.reason or 'permesso negato'}"


def _fail(error: str) -> ToolResult:
    return ToolResult(ok=False, content="", error=error)
