# jarvis.core
> Scheda modulo: ≤ 50 righe. Le altre sessioni leggono QUESTA invece del codice.

**Scopo.** Contratti, eventi, errori, config, logging, EventBus e Orchestrator: il nucleo da cui dipendono tutti gli altri moduli.
**Stato.** in sviluppo — ultimo task: T-103

## API pubblica
Contratti: vedi `docs/ai/CONTRACTS.md` (riassunto di `contracts.py`, `events.py`, `states.py`).
```python
# config.py
def load(config_dir: Path | None = None, *, env_file: Path | None = Path(".env")) -> JarvisConfig
class JarvisConfig  # frozen; sezioni come in config/default.yaml
# logging.py
def configure_logging(level="INFO", *, module_levels=None, log_file=None, console=True) -> None
def redact_secrets(logger, method, event_dict) -> event_dict   # processor structlog
# bus.py — publish non bloccante, una coda (256) + un task per sottoscrittore
class EventBus(*, queue_size=256, put_timeout_s=0.5, droppable=(), log_events=True)
    def subscribe(event_type | "*", handler: async (ev) -> None, *, name=None) -> Subscription
    def publish(event) -> None;  async def close(timeout_s=2.0) -> None
class Subscription:  async def unsubscribe(self) -> None
# orchestrator.py — possiede lo stato, un solo turno attivo
class Orchestrator(bus, llm: LLMClient, context: ContextBuilder, *, max_tokens=512,
                   temperature=0.6, cancel_on_new_input=True)
    def start(); async def stop(); async def submit(text, *, turn_id=None)
    async def cancel_turn(); async def wait_idle(); state; busy   # + FALLBACK_TEXT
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

## Log
`structlog.get_logger(__name__)`; console + `app.log_file` JSONL (5 × 5 MB). Oscurate le chiavi
`token|password|secret|key|pin|authorization` come parola intera (non `max_tokens`).

## Dipendenze
- interne: nessuna (è la base) · esterne: pydantic, pydantic-settings, pyyaml, structlog

## Limiti noti / TODO
- Nessun hot reload della config. Orchestrator: tool call ignorate fino a M3 (stato ACTING).
