"""ContextManager: costruisce i messaggi di ogni turno entro il budget runtime (ADR-004).

Il prompt è append-only: system (persona + profilo + riassunto) stabile e storia mai
riscritta fra un turno e l'altro; data/ora e ricordi vanno in coda al messaggio utente.
Quando la storia supera la soglia, i turni più vecchi vengono piegati nel riassunto in
background (dopo la risposta), poi la cache del server viene riscaldata (max_tokens 1).
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

import structlog

from jarvis.brain.context_utils import (
    italian_now,
    message_tokens,
    messages_tokens,
    tools_tokens,
    truncate_middle,
)
from jarvis.brain.prompts import load_prompt
from jarvis.core.config import RuntimeContextSection
from jarvis.core.contracts import ChatMessage, LLMClient, TextDelta, ToolSpec
from jarvis.core.errors import ConfigError, JarvisError

log = structlog.get_logger(__name__)


@dataclass(frozen=True)
class SectionCaps:
    """Tetti per sezione (REQUIREMENTS §6.1)."""

    persona: int = 1000
    tools: int = 2500
    profile: int = 500
    memories: int = 1500
    summary: int = 800


class ContextManager:
    """Implementa `contracts.ContextBuilder`."""

    def __init__(
        self,
        llm: LLMClient,
        budget: RuntimeContextSection,
        *,
        persona: str,
        profile: str = "",
        user_title: str = "Signore",
        caps: SectionCaps | None = None,
        clock: Callable[[], datetime] = datetime.now,
        fold_target_ratio: float = 0.5,
        min_recent_turns: int = 2,
    ) -> None:
        self._llm = llm
        self._count = llm.count_tokens
        self._caps = caps or SectionCaps()
        self._available = budget.total_tokens - budget.response_reserve_tokens
        self._trigger = int(self._available * budget.summary_trigger_ratio)
        self._fold_target = int(self._available * fold_target_ratio)
        self._min_recent = min_recent_turns * 2
        self._clock = clock
        self._user_title = user_title
        if self._count(persona) > self._caps.persona:
            raise ConfigError(f"persona oltre {self._caps.persona} token", key="persona")
        self._persona = persona
        self._profile = truncate_middle(profile, self._caps.profile, self._count)
        self._summary = ""
        self._system = self._render_system()
        self._history: list[ChatMessage] = []
        self._pending: tuple[str, ChatMessage] | None = None
        self._tools_tokens = 0
        self._fold_task: asyncio.Task[None] | None = None

    # --- API ContextBuilder -------------------------------------------------------------
    async def build(self, user_text: str, *, tools: list[ToolSpec]) -> list[ChatMessage]:
        self._tools_tokens = tools_tokens(tools, self._count)
        if self._tools_tokens > self._caps.tools:
            log.warning("context_tools_over_cap", tokens=self._tools_tokens, cap=self._caps.tools)
        user = ChatMessage(role="user", content=self._decorate(user_text))
        self._pending = (user_text, user)
        while self._used(extra=message_tokens(user, self._count)) > self._available:
            if not self._drop_oldest_turn():  # emergenza: niente riassunto, budget prima di tutto
                break
        messages = [self._system, *self._history, user]
        log.info(
            "context_built",
            system=message_tokens(self._system, self._count),
            tools=self._tools_tokens,
            history=messages_tokens(self._history, self._count),
            user=message_tokens(user, self._count),
            total=self._used(extra=message_tokens(user, self._count)),
            budget=self._available,
        )
        return messages

    async def record(self, user_text: str, assistant_text: str) -> None:
        pending, self._pending = self._pending, None
        if pending is not None and pending[0] == user_text:
            user = pending[1]  # esattamente ciò che il server ha già in cache
        else:
            user = ChatMessage(role="user", content=self._limit(user_text))
        answer = ChatMessage(role="assistant", content=self._limit(assistant_text))
        self._history += [user, answer]
        if self._used() > self._trigger and not self.folding:
            self._fold_task = asyncio.create_task(self._fold(), name="context-fold")

    # --- stato e manutenzione --------------------------------------------------------------
    @property
    def folding(self) -> bool:
        return self._fold_task is not None and not self._fold_task.done()

    @property
    def summary(self) -> str:
        return self._summary

    async def wait_background(self) -> None:
        if self._fold_task is not None:
            await asyncio.wait({self._fold_task})

    async def aclose(self) -> None:
        if self.folding and self._fold_task is not None:
            self._fold_task.cancel()
        await self.wait_background()

    async def reset(self) -> None:
        """Nuova conversazione: storia e riassunto azzerati (persona e profilo restano)."""
        await self.aclose()
        self._history, self._summary, self._pending = [], "", None
        self._system = self._render_system()

    def stats(self) -> dict[str, int]:
        """Token per sezione (stima) per `/ctx` e diagnostica."""
        return {
            "persona": self._count(self._persona),
            "profilo": self._count(self._profile),
            "riassunto": self._count(self._summary),
            "strumenti": self._tools_tokens,
            "storia": messages_tokens(self._history, self._count),
            "turni": len(self._history) // 2,
            "totale": self._used(),
            "budget": self._available,
        }

    async def warm_up(self) -> None:
        """Fa calcolare al server il prefisso attuale (system + storia): max_tokens 1."""
        try:
            async for _ in self._llm.stream_chat([self._system, *self._history], max_tokens=1):
                pass
        except JarvisError as exc:
            log.warning("context_warmup_failed", error=str(exc))

    # --- interni ---------------------------------------------------------------------------
    def _render_system(self) -> ChatMessage:
        parts = [self._persona.strip()]
        if self._profile:
            parts.append(f"Profilo di {self._user_title}:\n{self._profile.strip()}")
        if self._summary:
            parts.append(f"Riassunto della conversazione finora:\n{self._summary.strip()}")
        return ChatMessage(role="system", content="\n\n".join(parts))

    def _decorate(self, user_text: str, memories: str = "") -> str:
        """Testo utente + informazioni variabili in coda (mai nel system prompt)."""
        tail = f"[ora: {italian_now(self._clock())}]"
        if memories:
            tail += (
                "\n[ricordi: " + truncate_middle(memories, self._caps.memories, self._count) + "]"
            )
        return f"{self._limit(user_text)}\n\n{tail}"

    def _limit(self, text: str) -> str:
        return truncate_middle(text, self._available // 4, self._count)

    def _used(self, extra: int = 0) -> int:
        return (
            message_tokens(self._system, self._count)
            + self._tools_tokens
            + messages_tokens(self._history, self._count)
            + extra
        )

    def _drop_oldest_turn(self) -> bool:
        if not self._history:
            return False
        dropped, self._history = self._history[:2], self._history[2:]
        log.warning("context_turn_dropped", tokens=messages_tokens(dropped, self._count))
        return True

    def _select_fold(self) -> int:
        """Quanti messaggi (a coppie, dai più vecchi) piegare per scendere al target."""
        n, used = 0, self._used()
        limit = len(self._history) - self._min_recent
        while used > self._fold_target and n + 2 <= limit:
            used -= messages_tokens(self._history[n : n + 2], self._count)
            n += 2
        return n

    async def _fold(self) -> None:
        n = self._select_fold()
        if n == 0:
            return
        old = self._history[:n]
        try:
            summary = await self._summarize(old)
        except JarvisError as exc:
            log.error("context_summary_failed", error=str(exc))
            summary = self._summary  # budget prima di tutto: i turni escono comunque
        self._summary = truncate_middle(summary, self._caps.summary, self._count)
        self._system = self._render_system()
        self._history = self._history[n:]  # i turni aggiunti nel frattempo restano
        log.info(
            "context_folded",
            turns=n // 2,
            summary_tokens=self._count(self._summary),
            total=self._used(),
        )
        await self.warm_up()

    async def _summarize(self, turns: list[ChatMessage]) -> str:
        prompt = load_prompt(
            "summarizer", user_title=self._user_title, max_words=int(self._caps.summary * 0.5)
        )
        transcript = "\n".join(
            f"{'Utente' if m.role == 'user' else 'Assistente'}: {m.content}" for m in turns
        )
        if self._summary:
            transcript = f"Riassunto precedente: {self._summary}\n\n{transcript}"
        messages = [
            ChatMessage(role="system", content=prompt.text),
            ChatMessage(role="user", content=transcript),
        ]
        parts = [
            c.text
            async for c in self._llm.stream_chat(
                messages, max_tokens=self._caps.summary, temperature=0.2
            )
            if isinstance(c, TextDelta)
        ]
        return "".join(parts).strip()
