"""Ciclo di un turno con strumenti (T-302): LLM → chiamate → risultati → LLM, max N chiamate.

Il core non conosce le skill: riceve l'esecutore come funzione (`ToolExecutor`), che in
`app.py` è il ToolRouter di `jarvis.skills` (validazione, permessi, timeout, retry).
"""

from __future__ import annotations

import time
from collections.abc import Awaitable, Callable
from uuid import UUID

import structlog

from jarvis.core.bus import EventBus
from jarvis.core.contracts import (
    ChatMessage,
    LLMClient,
    TextDelta,
    ToolCall,
    ToolCallChunk,
    ToolContext,
    ToolResult,
    ToolSpec,
)
from jarvis.core.events import ToolCallCompleted, ToolCallRequested
from jarvis.core.grounding import MISSING, invented_args
from jarvis.core.states import AssistantState
from jarvis.core.untrusted import wrap_untrusted

log = structlog.get_logger(__name__)
ToolExecutor = Callable[[ToolCall, ToolContext], Awaitable[ToolResult]]
LIMIT_REACHED = "limite di chiamate a strumenti per questo turno raggiunto: rispondi ora"
MISSING_INPUT = "non eseguito: manca un dato che l'utente non ha detto ({what}). Chiedilo ora"
DECISION_TEMPERATURE = 0.2  # decisioni stabili
DECISION_KEEP = 3  # messaggi prima del turno (utente compreso) visti dal passo di decisione


def decision_messages(system: str, messages: list[ChatMessage], anchor: int) -> list[ChatMessage]:
    """Contesto del passo di decisione (ADR-009): prompt snello + ultimi messaggi, senza le
    regole di stile della persona, che col 9B sopprimono le chiamate agli strumenti.

    La finestra è ancorata all'inizio del turno (`anchor`): i passi successivi dello stesso
    turno estendono il prompt precedente invece di farlo scorrere, e la cache resta valida.
    """
    before = [m for m in messages[:anchor] if m.role != "system"][-DECISION_KEEP:]
    return [ChatMessage(role="system", content=system), *before, *messages[anchor:]]


def render_result(result: ToolResult) -> str:
    """Testo del messaggio `tool` per il modello: errori espliciti, mai silenzio; i contenuti
    non fidati (anche negli errori) sono delimitati come dati (T-305)."""
    if result.ok:
        return wrap_untrusted(result.content) if result.untrusted else result.content or "ok"
    detail = f"{result.error or 'operazione non riuscita'}. {result.content}".strip()
    return f"ERRORE: {wrap_untrusted(detail) if result.untrusted else detail}"


class ToolLoop:
    """Un oggetto per turno. `tool_ok` diventa True al primo ToolResult positivo."""

    def __init__(
        self,
        llm: LLMClient,
        bus: EventBus,
        *,
        execute: ToolExecutor | None,
        set_state: Callable[[AssistantState], None],
        max_calls: int = 5,
        max_tokens: int = 512,
        temperature: float = 0.6,
        decision_prompt: str | None = None,
    ) -> None:
        self._llm = llm
        self._decision_prompt = decision_prompt
        self._bus = bus
        self._execute = execute
        self._set_state = set_state
        self._max_calls = max_calls
        self._max_tokens = max_tokens
        self._temperature = temperature
        self.calls = 0
        self.tool_ok = False
        self.untrusted = False
        self.missing_input = False  # un dato indispensabile va chiesto all'utente (T-306)
        self._said: tuple[str, str] | None = None  # parole dell'utente, scambio precedente
        self._specs: dict[str, ToolSpec] = {}
        self.first_token: float | None = None
        self._last_char = ""  # per separare il testo di round diversi

    async def run(
        self,
        messages: list[ChatMessage],
        specs: list[ToolSpec],
        turn_id: UUID,
        emit: Callable[[str], None],
        *,
        said: tuple[str, str] | None = None,
    ) -> None:
        """Esegue il turno; il testo per l'utente esce da `emit`, man mano che arriva.
        `said`: parole dell'utente e scambio precedente, per riconoscere i dati inventati."""
        self._said, self._specs = said, {s.name: s for s in specs}
        offered = specs if self._execute is not None else []
        if offered and self._decision_prompt is not None:
            # ADR-009/T-307: le chiamate le decide solo il passo snello (anche in catena); la
            # risposta parlata non riceve mai strumenti, così il suo prompt resta identico tra
            # i turni e la cache di prefisso del modello ibrido non si perde.
            anchor = len(messages)
            while self.calls < self._max_calls:
                calls = await self._decide(messages, offered, anchor)
                if not calls:
                    break
                await self._act(messages, "", calls, turn_id)
                if self.missing_input:  # inutile insistere: il modello inventerebbe ancora
                    break
            offered = []
        while True:
            text, calls = await self._stream(messages, offered, emit)
            if not calls:
                return
            await self._act(messages, text, calls, turn_id)
            if self.calls >= self._max_calls and offered:
                offered = []  # risposta finale senza strumenti, e il modello lo sa
                last = messages[-1]
                messages[-1] = last.model_copy(
                    update={"content": f"{last.content} ({LIMIT_REACHED})"}
                )

    async def _decide(
        self, messages: list[ChatMessage], specs: list[ToolSpec], anchor: int
    ) -> list[ToolCall]:
        """Passo di decisione: solo chiamate a strumenti; al primo testo si chiude lo stream."""
        assert self._decision_prompt is not None
        t0 = time.monotonic()
        calls: list[ToolCall] = []
        stream = self._llm.stream_chat(
            decision_messages(self._decision_prompt, messages, anchor),
            tools=specs,
            max_tokens=self._max_tokens,
            temperature=DECISION_TEMPERATURE,
        )
        try:
            async for chunk in stream:
                if isinstance(chunk, ToolCallChunk):
                    calls.append(chunk.call)
                elif isinstance(chunk, TextDelta) and chunk.text.strip() and not calls:
                    break  # nessuno strumento: risponde la persona completa
        finally:
            close = getattr(stream, "aclose", None)
            if close is not None:
                await close()  # chiudere lo stream = annullare la richiesta (contratto LLM)
        log.info("tool_decision", calls=[c.tool for c in calls], ms=_ms_since(t0))
        return calls

    async def _act(
        self, messages: list[ChatMessage], text: str, calls: list[ToolCall], turn_id: UUID
    ) -> None:
        """Esegue le chiamate e le aggiunge alla conversazione del turno (con i risultati)."""
        messages.append(ChatMessage(role="assistant", content=text, tool_calls=tuple(calls)))
        self._set_state(AssistantState.ACTING)
        for call in calls:
            result = await self._run_call(call, turn_id)
            messages.append(
                ChatMessage(role="tool", content=render_result(result), tool_call_id=call.call_id)
            )
        self._set_state(AssistantState.THINKING)

    async def _stream(
        self, messages: list[ChatMessage], specs: list[ToolSpec], emit: Callable[[str], None]
    ) -> tuple[str, list[ToolCall]]:
        parts: list[str] = []
        calls: list[ToolCall] = []
        async for chunk in self._llm.stream_chat(
            messages,
            tools=specs or None,
            max_tokens=self._max_tokens,
            temperature=self._temperature,
        ):
            if isinstance(chunk, TextDelta) and chunk.text:
                self.first_token = self.first_token or time.monotonic()
                if not parts and self._last_char and not self._last_char.isspace():
                    emit(" ")  # testo prima dello strumento + testo dopo: frasi distinte
                parts.append(chunk.text)
                emit(chunk.text)
                self._last_char = chunk.text[-1]
            elif isinstance(chunk, ToolCallChunk):
                if specs:
                    calls.append(chunk.call)
                else:  # strumenti non offerti (limite o nessun esecutore): si ignora
                    log.warning("tool_call_not_offered", tool=chunk.call.tool)
        return "".join(parts), calls

    async def _run_call(self, call: ToolCall, turn_id: UUID) -> ToolResult:
        if self.calls >= self._max_calls or self._execute is None:
            return ToolResult(ok=False, content="", error=LIMIT_REACHED)
        self.calls += 1
        self._bus.publish(
            ToolCallRequested(call_id=call.call_id, tool=call.tool, args=call.args, turn_id=turn_id)
        )
        ctx = ToolContext(turn_id=turn_id, untrusted_in_turn=self.untrusted)
        result = self._ask_missing(call) or await self._execute(call, ctx)
        self.tool_ok = self.tool_ok or result.ok
        self.missing_input = self.missing_input or bool((result.data or {}).get("missing_input"))
        self.untrusted = self.untrusted or result.untrusted
        self._bus.publish(ToolCallCompleted(call_id=call.call_id, result=result, turn_id=turn_id))
        log.info("tool_call_done", tool=call.tool, ok=result.ok, error=result.error)
        return result

    def _ask_missing(self, call: ToolCall) -> ToolResult | None:
        """Blocca la chiamata se un argomento indispensabile l'ha inventato il modello."""
        spec = self._specs.get(call.tool)
        if (
            self._said is None
            or spec is None
            or not (what := invented_args(call, spec, *self._said))
        ):
            return None
        error = MISSING_INPUT.format(what=", ".join(what))
        return ToolResult(ok=False, content="", error=error, data=MISSING)


def _ms_since(t0: float) -> int:
    return int((time.monotonic() - t0) * 1000)
