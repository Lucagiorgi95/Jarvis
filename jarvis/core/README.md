# jarvis.core
> Scheda modulo: ≤ 50 righe. Le altre sessioni leggono QUESTA invece del codice.

**Scopo.** Contratti, eventi, errori, config, logging, EventBus e Orchestrator: il nucleo da cui dipendono tutti gli altri moduli.
**Stato.** in sviluppo — ultimo task: T-004 (contratti v1.0 congelati)

## API pubblica
Contratti: vedi `docs/ai/CONTRACTS.md` (riassunto di `contracts.py`, `events.py`, `states.py`).
```python
# config.py
def load(config_dir: Path | None = None, *, env_file: Path | None = Path(".env")) -> JarvisConfig
class JarvisConfig  # frozen; sezioni: app, llm, runtime_context, voice, memory,
                    # security, api, integrations (vedi config/default.yaml)
# logging.py
def configure_logging(level="INFO", *, module_levels=None, log_file=None, console=True) -> None
def redact_secrets(logger, method, event_dict) -> event_dict   # processor structlog
# errors.py
JarvisError → ConfigError(key) · ExternalServiceError(service, recoverable)
            · PermissionDenied · ToolTimeout · ContractViolation
```

## Configurazione
Ordine (l'ultimo vince): `config/default.yaml` → `config/local.yaml` → `.env` →
variabili `JARVIS__SEZIONE__CHIAVE` (es. `JARVIS__VOICE__VAD__SILENCE_MS=900`).
Cartella alternativa: `JARVIS_CONFIG_DIR`. Chiavi sconosciute = errore. Segreti: `SecretStr`.

## Log
- `log = structlog.get_logger(__name__)`; console leggibile + `app.log_file` JSONL (5 × 5 MB).
- Oscurate le chiavi `token|password|secret|key|pin|authorization` come parola intera
  (`api_key`, `access_token`), non i conteggi (`max_tokens`). `SecretStr` sempre oscurato.

## Dipendenze
- interne: nessuna (è la base)
- esterne: pydantic, pydantic-settings, pyyaml, structlog (tutte MIT/BSD)

## Limiti noti / TODO
- Nessun hot reload della config (fuori ambito T-003).
- EventBus e Orchestrator: T-102, T-103.
