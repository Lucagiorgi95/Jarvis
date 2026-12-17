# jarvis.core
> Scheda modulo: ≤ 50 righe. Le altre sessioni leggono QUESTA invece del codice.

**Scopo.** Contratti, eventi, errori, config, logging, EventBus e Orchestrator: il nucleo da cui dipendono tutti gli altri moduli.
**Stato.** in sviluppo — ultimo task: T-300

## API pubblica
Contratti: vedi `docs/ai/CONTRACTS.md` (riassunto di `contracts.py`, `events.py`, `states.py`).
```python
# config.py
load(config_dir=None, *, env_file=Path(".env")) -> JarvisConfig   # frozen, come default.yaml
# logging.py: configure_logging(level, *, module_levels, log_file, console); redact_secrets
# bus.py — publish non bloccante, una coda (256) + un task per sottoscrittore
class EventBus(*, queue_size=256, put_timeout_s=0.5, droppable=(), log_events=True)
    subscribe(event_type | "*", async handler, *, name=None) -> Subscription (.unsubscribe())
    publish(event) -> None;  async close(timeout_s=2.0) -> None
# orchestrator.py — possiede lo stato, un solo turno attivo
class Orchestrator(bus, llm, context, *, max_tokens=512, temperature=0.6,
                   cancel_on_new_input=True, speech_text=None, follow_up=False,
                   voice_output=False, claim_check=None)   # voice_output: fine = PlaybackFinished
    start(); stop(); submit(text, *, turn_id=None); cancel_turn(); wait_idle(); state; busy
is_stop_command(text) -> bool   # "basta", "stop"… a voce → CancelRequested, nessun turno LLM
# honesty.py — ClaimFilter(is_claim, *, allowed, hold_words=3).feed(delta)/flush() -> testo
#   trattiene solo la coda a rischio ("ho …", "è …"); affermazione senza ToolResult → frase onesta
# errors.py
JarvisError → ConfigError(key) · ExternalServiceError(service, recoverable)
            · PermissionDenied · ToolTimeout · ContractViolation
```

## Configurazione
`default.yaml` → `local.yaml` → `.env` → env `JARVIS__SEZIONE__CHIAVE` (l'ultimo vince);
cartella: `JARVIS_CONFIG_DIR`. Chiavi sconosciute = errore. Segreti: `SecretStr`.

## Comportamento
- Bus: handler che fallisce → `ErrorOccurred(module=nome)`; coda piena → `droppable` scarta il
  più vecchio, gli altri vanno in overflow ordinato. Orchestrator: `UserTextInput`,
  `TranscriptReady`, `CancelRequested` → `StateChanged`, `AssistantTextDelta`, `AssistantMessage`
  (o `ErrorOccurred` + ripiego); `context.record()` dopo la risposta, mai su turno annullato.
- Voce: wake → LISTENING → SpeechEnded → TRANSCRIBING → THINKING → PlaybackStarted → SPEAKING
  → PlaybackFinished → FOLLOW_UP/IDLE; BargeIn annulla e torna in LISTENING.

## Log
`structlog.get_logger(__name__)`; console + `app.log_file` JSONL (5 × 5 MB). Oscurate le chiavi
`token|password|secret|key|pin|authorization` come parola intera (non `max_tokens`).

## Dipendenze e limiti
- Nessuna interna (è la base) · esterne: pydantic, pydantic-settings, pyyaml, structlog.
- Nessun hot reload della config. Orchestrator: tool call ignorate fino a T-302 (ACTING).
