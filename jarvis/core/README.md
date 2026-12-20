# jarvis.core
> Scheda modulo: ≤ 50 righe. Le altre sessioni leggono QUESTA invece del codice.

**Scopo.** Contratti, eventi, errori, config, logging, EventBus e Orchestrator: il nucleo da cui dipendono tutti gli altri moduli.
**Stato.** in sviluppo — ultimo task: T-306

## API pubblica (contratti: `docs/ai/CONTRACTS.md` = contracts/events/states.py)
```python
# config.py — load(config_dir=None, *, env_file=Path(".env")) -> JarvisConfig (frozen)
# logging.py: configure_logging(level, *, module_levels, log_file, console); redact_secrets
class EventBus(*, queue_size=256, put_timeout_s=0.5, droppable=(), log_events=True)
    subscribe(event_type | "*", async handler) -> Subscription (.unsubscribe())  # coda 256 + task
    publish(event) -> None;  async close(timeout_s=2.0) -> None
# orchestrator.py — possiede lo stato, un solo turno attivo
class Orchestrator(bus, llm, context, *, max_tokens=512, temperature=0.6,
                   cancel_on_new_input=True, speech_text=None, follow_up=False,
                   voice_output=False, claim_check=None, tools=None, execute_tool=None,
                   max_tool_calls=5, decision_prompt=None, confirm_timeout_s=20, verify_pin=None)
    start(); stop(); submit(text, *, turn_id=None); cancel_turn(); wait_idle(); state; busy
is_stop_command(text) -> bool   # "basta", "stop"… a voce → CancelRequested, nessun turno LLM
# honesty.py — ClaimFilter(is_claim, *, allowed, missing, hold_words=3).feed(delta)/flush() -> testo
#   trattiene solo la coda a rischio ("ho …", "è …"); affermazione senza ToolResult → frase onesta
# tool_loop.py — ToolLoop: decisione snella in ciclo (ADR-009) → chiamate → risposta senza tools;
#   THINKING↔ACTING, ToolCallRequested/Completed, max N chiamate, errori come testo al modello
# grounding.py — dati inventati (ADR-011): SOURCE_KEY nello schema, invented_args(), RequestMemory
# untrusted.py — wrap_untrusted(text): contenuti esterni delimitati (T-305)
# confirm.py — ConfirmationDesk (orchestrator.confirmations): request(call, spec, decision) ->
#   bool; Required+SpeakRequest → AWAITING_CONFIRMATION; submit("sì"/"no") risponde; timeout = no
# errors.py — JarvisError → ConfigError(key) · ExternalServiceError(service, recoverable)
#   · PermissionDenied · ToolTimeout · ContractViolation
```

## Configurazione
`default.yaml` → `local.yaml` → `.env` → env `JARVIS__SEZIONE__CHIAVE` (l'ultimo vince);
cartella: `JARVIS_CONFIG_DIR`. Chiavi sconosciute = errore. Segreti: `SecretStr`.

## Comportamento
- Bus: handler che fallisce → `ErrorOccurred(module=nome)`; coda piena → `droppable` scarta il
  più vecchio, gli altri vanno in overflow ordinato. Orchestrator: `UserTextInput`,
  `TranscriptReady`, `CancelRequested` → `StateChanged`, `AssistantTextDelta`, `AssistantMessage`
  (o `ErrorOccurred` + ripiego); `context.record()` dopo la risposta, mai su turno annullato.
- Voce: wake → LISTENING → TRANSCRIBING → THINKING → SPEAKING → FOLLOW_UP/IDLE; BargeIn → LISTENING.

## Log
`structlog`; console + `app.log_file` JSONL (5 × 5 MB); oscurate le chiavi `token|password|…`.

## Dipendenze e limiti
- Nessuna interna (è la base) · esterne: pydantic, pydantic-settings, pyyaml, structlog.
- Nessun hot reload della config. La storia registra solo la risposta finale (non i `tool`).
