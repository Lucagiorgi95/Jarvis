# REPO MAP
> Generato da `tools/repo_map.py` il 2026-12-17 13:39 (dettaglio 2). Non modificare a mano.
> Formato: `file` (righe) — docstring; sotto, simboli pubblici.

## jarvis/
- `jarvis/__init__.py` (4) — J.A.R.V.I.S. Local: assistente personale vocale in italiano, 100% locale.
- `jarvis/app.py` (4) — Composition root: costruisce e collega i moduli. Unico punto che importa tutto.
- `jarvis/cli.py` (26) — Riga di comando `jarvis`.
  - version() -> None
  - main() -> None

## jarvis/api/
- `jarvis/api/__init__.py` (2) — jarvis.api: API locale FastAPI + WebSocket per l'HUD.

## jarvis/brain/
- `jarvis/brain/__init__.py` (2) — jarvis.brain: Persona, prompt versionati e ContextManager.

## jarvis/core/
- `jarvis/core/__init__.py` (2) — jarvis.core: Contratti, eventi, errori, config, logging, EventBus e Orchestrator.
- `jarvis/core/config.py` (181) — Configurazione tipizzata: default.yaml → local.yaml → variabili `JARVIS__SEZIONE__CHIAVE`.
  - class AppSection(_Section)
  - class LLMSection(_Section)
  - class RuntimeContextSection(_Section)
  - class VADSection(_Section)
  - class STTSection(_Section)
  - class TTSSection(_Section)
  - class VoiceSection(_Section)
  - class MemorySection(_Section)
  - class SecuritySection(_Section)
  - class ApiSection(_Section)
  - class IntegrationToggle(_Section)
  - class IntegrationsSection(_Section)
  - class JarvisConfig(BaseSettings): settings_customise_sources(settings_cls: type[BaseSettings], init_settings: PydanticBaseSettingsSource, env_settin...) -> tuple[PydanticBaseSettingsSource, ...]
  - load(config_dir: Path | None=None, *, env_file: Path | None=Path('.env')) -> JarvisConfig
- `jarvis/core/errors.py` (40) — Gerarchia degli errori di Jarvis (CONTRACTS.md §7).
  - class JarvisError(Exception)
  - class ConfigError(JarvisError)
  - class ExternalServiceError(JarvisError)
  - class PermissionDenied(JarvisError)
  - class ToolTimeout(JarvisError)
  - class ContractViolation(JarvisError)
- `jarvis/core/logging.py` (104) — Log strutturati: console leggibile + file JSON con rotazione, livello per modulo.
  - redact_secrets(_logger: Any, _method: str, event_dict: MutableMapping[str, Any]) -> MutableMapping[str, Any]
  - configure_logging(level: str='INFO', *, module_levels: Mapping[str, str] | None=None, log_file: Path | No...) -> None

## jarvis/llm/
- `jarvis/llm/__init__.py` (2) — jarvis.llm: client verso il server LLM locale (API compatibile OpenAI).

## jarvis/memory/
- `jarvis/memory/__init__.py` (2) — jarvis.memory: Memoria a lungo termine.

## jarvis/scheduler/
- `jarvis/scheduler/__init__.py` (2) — jarvis.scheduler: Promemoria, routine e proattività (APScheduler).

## jarvis/security/
- `jarvis/security/__init__.py` (2) — jarvis.security: Permission Gate L0-L3, conferme, audit log, contenuti non fidati.

## jarvis/skills/
- `jarvis/skills/__init__.py` (2) — jarvis.skills: strumenti di Jarvis (skill interne e client MCP).

## jarvis/voice/
- `jarvis/voice/__init__.py` (2) — jarvis.voice: Pipeline vocale.

