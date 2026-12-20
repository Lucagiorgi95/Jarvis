"""Orchestrator: possiede lo stato dell'assistente e conduce il turno di dialogo.

Percorso testuale (M1): input → ContextBuilder → LLM in streaming → delta e messaggio finale.
Un solo turno attivo; un nuovo input annulla quello in corso (se configurato).
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Callable
from uuid import UUID, uuid4

import structlog

from jarvis.core.bus import EventBus, Subscription
from jarvis.core.commands import (
    PRIVATE_OFF_TEXT,
    PRIVATE_ON_TEXT,
    is_stop_command,
    privacy_command,
)
from jarvis.core.confirm import ConfirmationDesk, Via
from jarvis.core.contracts import ContextBuilder, LLMClient, ToolSpec
from jarvis.core.errors import JarvisError
from jarvis.core.events import (
    AssistantMessage,
    AssistantTextDelta,
    BargeIn,
    CancelRequested,
    ErrorOccurred,
    PlaybackFinished,
    PlaybackStarted,
    PrivacyChanged,
    SpeakRequest,
    SpeechEnded,
    SpeechStarted,
    StateChanged,
    TranscriptReady,
    UserTextInput,
    WakeWordDetected,
)
from jarvis.core.grounding import RequestMemory
from jarvis.core.honesty import ClaimFilter
from jarvis.core.states import AssistantState, can_transition, check_transition
from jarvis.core.tool_loop import ToolExecutor, ToolLoop

S = AssistantState

log = structlog.get_logger(__name__)
FALLBACK_TEXT = "Il mio modulo di ragionamento non risponde, riprovo tra poco."


class Orchestrator:
    """Direttore d'orchestra del turno. `start()` si iscrive al bus, `stop()` chiude."""

    def __init__(
        self,
        bus: EventBus,
        llm: LLMClient,
        context: ContextBuilder,
        *,
        max_tokens: int = 512,
        temperature: float = 0.6,
        cancel_on_new_input: bool = True,
        speech_text: Callable[[str], str] | None = None,
        follow_up: bool = False,
        voice_output: bool = False,
        claim_check: Callable[[str], bool] | None = None,
        tools: Callable[[str], list[ToolSpec]] | None = None,
        execute_tool: ToolExecutor | None = None,
        max_tool_calls: int = 5,
        decision_prompt: str | None = None,
        confirm_timeout_s: float = 20.0,
        verify_pin: Callable[[str], bool] | None = None,
    ) -> None:
        self._bus = bus
        self._llm = llm
        self._context = context
        self._max_tokens = max_tokens
        self._temperature = temperature
        self._cancel_on_new_input = cancel_on_new_input
        self._speech_text = speech_text or (lambda text: text)  # es. normalize_it (ADR-007)
        self._follow_up = follow_up  # dopo la risposta parlata: ascolto senza wake word
        self._voice_output = voice_output  # risposte parlate: lo stato lo chiude PlaybackFinished
        self._claim_check = claim_check  # linea rossa: azioni dichiarate senza ToolResult (T-300)
        self._tools = tools  # strumenti da offrire per il testo dell'utente (ToolRouter.tools_for)
        self._execute_tool = execute_tool  # ToolRouter.execute (T-302)
        self._max_tool_calls = max_tool_calls
        self._decision_prompt = decision_prompt  # passo di decisione snello (ADR-009)
        self.confirmations = ConfirmationDesk(  # conferme L2/L3 (T-303): il ToolRouter le chiede
            bus,
            set_state=lambda state: self._set_state(state, None),
            timeout_s=confirm_timeout_s,
            verify_pin=verify_pin,
        )
        self._requests = RequestMemory()  # dato mancante chiesto all'utente (T-306)
        self._private = False  # modalità privata: nessun ascolto dopo la risposta
        self._state = AssistantState.IDLE
        self._turn: asyncio.Task[None] | None = None
        self._subs: list[Subscription] = []

    @property
    def state(self) -> AssistantState:
        return self._state

    @property
    def busy(self) -> bool:
        return self._turn is not None and not self._turn.done()

    def start(self) -> None:
        self._subs = [
            self._bus.subscribe(UserTextInput, self._on_text, name="orchestrator.text"),
            self._bus.subscribe(TranscriptReady, self._on_transcript, name="orchestrator.stt"),
            self._bus.subscribe(CancelRequested, self._on_cancel, name="orchestrator.cancel"),
            self._bus.subscribe(PrivacyChanged, self._on_privacy, name="orchestrator.privacy"),
            *self._voice_subscriptions(),
        ]

    def disable_voice(self) -> None:
        """Voce non disponibile all'avvio: si continua solo per iscritto."""
        self._voice_output = self._follow_up = False

    async def stop(self) -> None:
        await self.cancel_turn()
        for sub in self._subs:
            await sub.unsubscribe()
        self._subs = []

    async def wait_idle(self) -> None:
        """Attende la fine del turno in corso (utile a CLI e test)."""
        if self._turn is not None:
            await asyncio.wait({self._turn})  # non assorbe la cancellazione di chi attende

    async def _on_text(self, event: UserTextInput) -> None:
        if self._privacy_phrase(event.text):
            return
        via: Via = "hud" if event.source == "hud" else "cli"
        await self.submit(event.text, turn_id=event.turn_id, via=via)

    async def _on_transcript(self, event: TranscriptReady) -> None:
        if is_stop_command(event.text):  # niente turno LLM: si ferma tutto (≤ 300 ms)
            log.info("voice_stop_command")
            self._bus.publish(CancelRequested(reason="comando vocale", turn_id=event.turn_id))
        elif self._privacy_phrase(event.text):
            if self._state is S.TRANSCRIBING:
                self._set_state(S.IDLE, event.turn_id)
        elif event.text.strip():
            await self.submit(event.text, turn_id=event.turn_id, via="voice")
        elif self._state is S.TRANSCRIBING:  # niente di comprensibile: si torna a riposo
            self._set_state(S.IDLE, event.turn_id)

    def _privacy_phrase(self, text: str) -> bool:
        """ "Modalità privata": effetto immediato, senza passare dall'LLM (FR-SEC-008)."""
        on = privacy_command(text)
        if on is None:
            return False
        self._bus.publish(PrivacyChanged(on=on))
        self._bus.publish(SpeakRequest(text=PRIVATE_ON_TEXT if on else PRIVATE_OFF_TEXT))
        return True

    async def _on_privacy(self, event: PrivacyChanged) -> None:
        self._private = event.on
        log.info("privacy_changed", on=event.on)
        if event.on and self._state in (S.LISTENING, S.FOLLOW_UP):
            self._set_state(S.IDLE, event.turn_id)

    async def _on_cancel(self, event: CancelRequested) -> None:
        log.info("turn_cancel_requested", reason=event.reason)
        await self.cancel_turn()
        self._set_state(S.IDLE, event.turn_id)

    # --- percorso vocale (M2): gli eventi muovono lo stato solo se la transizione ha senso ---
    def _voice_subscriptions(self) -> list[Subscription]:
        sub, name = self._bus.subscribe, "orchestrator.voice"
        return [
            sub(WakeWordDetected, self._on_wake, name=name),
            sub(SpeechStarted, self._on_speech_started, name=name),
            sub(SpeechEnded, self._on_speech_ended, name=name),
            sub(BargeIn, self._on_barge_in, name=name),
            sub(PlaybackStarted, self._on_playback_started, name=name),
            sub(PlaybackFinished, self._on_playback_finished, name=name),
        ]

    async def _on_wake(self, event: WakeWordDetected) -> None:
        if self._state in (S.IDLE, S.FOLLOW_UP):
            self._set_state(S.LISTENING, event.turn_id)

    async def _on_speech_started(self, event: SpeechStarted) -> None:
        if self._state is S.FOLLOW_UP:
            self._set_state(S.LISTENING, event.turn_id)

    async def _on_speech_ended(self, event: SpeechEnded) -> None:
        if self._state is S.LISTENING:
            self._set_state(S.TRANSCRIBING, event.turn_id)

    async def _on_barge_in(self, event: BargeIn) -> None:
        """L'utente parla sopra Jarvis: turno annullato, si ascolta subito."""
        await self.cancel_turn()
        if self._state is not S.LISTENING:
            self._set_state(S.IDLE, event.turn_id)
            self._set_state(S.LISTENING, event.turn_id)

    async def _on_playback_started(self, event: PlaybackStarted) -> None:
        if self._state in (S.THINKING, S.IDLE):
            self._set_state(S.SPEAKING, event.turn_id)

    async def _on_playback_finished(self, event: PlaybackFinished) -> None:
        if self._state is S.SPEAKING:
            self._set_state(
                S.FOLLOW_UP if self._follow_up and not self._private else S.IDLE, event.turn_id
            )
        elif self._state is S.THINKING and not self.busy:  # risposta senza audio (vuota/errore)
            self._set_state(S.IDLE, event.turn_id)

    async def submit(self, text: str, *, turn_id: UUID | None = None, via: Via = "cli") -> None:
        """Avvia un turno; se ce n'è già uno lo annulla o ignora il nuovo input. Con una
        conferma in attesa il testo è la risposta ("sì"/"no"), non una nuova richiesta."""
        if self.confirmations.answer(text, via):
            return
        if self.busy:
            if not self._cancel_on_new_input:
                log.info("input_ignored_busy")
                return
            await self.cancel_turn()
        tid = turn_id or uuid4()
        self._turn = asyncio.create_task(self._run_turn(tid, text), name=f"turn:{tid}")

    async def cancel_turn(self) -> None:
        if self.busy and self._turn is not None:
            self._turn.cancel()
            await asyncio.wait({self._turn})

    def _set_state(self, new: AssistantState, turn_id: UUID | None) -> None:
        if new is self._state:
            return
        check_transition(self._state, new)
        old, self._state = self._state, new
        self._bus.publish(StateChanged(old=old, new=new, turn_id=turn_id))

    def _new_loop(self, turn_id: UUID) -> ToolLoop:
        return ToolLoop(
            self._llm,
            self._bus,
            execute=self._execute_tool,
            set_state=lambda state: self._set_state(state, turn_id),
            max_calls=self._max_tool_calls,
            max_tokens=self._max_tokens,
            temperature=self._temperature,
            decision_prompt=self._decision_prompt,
        )

    def _emit(self, text: str, parts: list[str], turn_id: UUID) -> None:
        if text:
            parts.append(text)
            self._bus.publish(AssistantTextDelta(text=text, turn_id=turn_id))

    async def _run_turn(self, turn_id: UUID, text: str) -> None:
        t0 = time.monotonic()
        parts: list[str] = []
        loop = self._new_loop(turn_id)
        guard = (  # linea rossa: un'azione si può dichiarare solo dopo un ToolResult positivo
            ClaimFilter(
                self._claim_check,
                allowed=lambda: loop.tool_ok,
                missing=lambda: loop.missing_input,
            )
            if self._claim_check
            else None
        )
        if not can_transition(self._state, S.THINKING):
            self._set_state(S.IDLE, turn_id)  # es. testo da CLI mentre Jarvis parla
        self._set_state(S.THINKING, turn_id)
        try:
            said, specs = self._requests.begin(text, self._tools(text) if self._tools else [])
            messages = await self._context.build(text, tools=specs)
            await loop.run(
                messages,
                specs,
                turn_id,
                emit=lambda t: self._emit(guard.feed(t) if guard else t, parts, turn_id),
                said=(said, self._requests.context),
            )
            if guard is not None:
                self._emit(guard.flush(), parts, turn_id)
                if guard.triggered:
                    log.warning(
                        "honesty_guard_triggered", count=guard.triggered, turn_id=str(turn_id)
                    )
            answer = "".join(parts).strip()
            self._requests.end(text, answer, said, specs, missing=loop.missing_input)
            self._bus.publish(
                AssistantMessage(
                    text=answer, spoken_text=self._speech_text(answer), turn_id=turn_id
                )
            )
            if not self._voice_output:  # a voce resta THINKING → SPEAKING → PlaybackFinished
                self._set_state(S.IDLE, turn_id)
            log.info(
                "turn_done",
                turn_id=str(turn_id),
                ttft_ms=_ms(t0, loop.first_token),
                tool_calls=loop.calls,
                total_ms=_ms(t0, time.monotonic()),
                chars=len(answer),
            )
            await self._context.record(text, answer)  # dopo la risposta: fuori dal percorso critico
        except asyncio.CancelledError:
            log.info("turn_cancelled", turn_id=str(turn_id), partial_chars=len("".join(parts)))
            self._set_state(AssistantState.IDLE, turn_id)
            raise
        except Exception as exc:  # qualunque errore: ripiego e IDLE, Jarvis non resta bloccato
            if isinstance(exc, JarvisError):
                log.error("turn_failed", turn_id=str(turn_id), error=str(exc))
            else:
                log.exception("turn_crashed", turn_id=str(turn_id))
            self._bus.publish(
                ErrorOccurred(module="llm", message=str(exc), recoverable=True, turn_id=turn_id)
            )
            self._bus.publish(AssistantTextDelta(text=FALLBACK_TEXT, turn_id=turn_id))
            self._bus.publish(
                AssistantMessage(text=FALLBACK_TEXT, spoken_text=FALLBACK_TEXT, turn_id=turn_id)
            )
            self._set_state(AssistantState.IDLE, turn_id)


def _ms(start: float, end: float | None) -> int | None:
    return None if end is None else round((end - start) * 1000)
