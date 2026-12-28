"""Configurazione tipizzata: default.yaml → local.yaml → variabili `JARVIS__SEZIONE__CHIAVE`.

La configurazione viene validata all'avvio; ogni errore diventa `ConfigError` con il
percorso della chiave (FR-ADM-002). I segreti sono `SecretStr` e non compaiono nei log.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, SecretStr, ValidationError, field_validator
from pydantic_settings import BaseSettings, PydanticBaseSettingsSource, SettingsConfigDict

from jarvis.core.errors import ConfigError

LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR"]
CONFIG_DIR_ENV = "JARVIS_CONFIG_DIR"


class _Section(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class AppSection(_Section):
    name: str = "Jarvis"
    language: str = "it"
    user_title: str = "Signore"
    humor_level: int = Field(1, ge=0, le=3)  # ironia della persona (0–3)
    data_dir: Path = Path("data")
    models_dir: Path = Path("models")  # modelli voce scaricati (mai nel repository)
    log_level: LogLevel = "INFO"
    log_levels: dict[str, LogLevel] = Field(default_factory=dict)  # per modulo
    log_file: Path | None = Path("data/logs/jarvis.jsonl")

    @field_validator("log_file", mode="before")
    @classmethod
    def _empty_means_none(cls, value: object) -> object:
        """`JARVIS__APP__LOG_FILE=` (vuoto) disattiva il file di log invece di puntare a '.'."""
        return None if isinstance(value, str) and not value.strip() else value


class LLMSection(_Section):
    base_url: str = "http://127.0.0.1:11434/v1"
    model: str = "jarvis-qwen3.5-9b-cc-16k"  # alias Ollama di qwen3.5:9b-cc (ADR-010)
    disable_thinking: bool = True  # reasoning_effort "none": il thinking rovina la latenza
    api_key: SecretStr | None = None
    connect_timeout_s: float = Field(2.0, gt=0)
    first_token_timeout_s: float = Field(90.0, gt=0)  # modello da caricare: fino a ~50 s
    timeout_s: float = Field(120.0, gt=0)  # durata massima di una risposta
    max_retries: int = Field(2, ge=0, le=5)
    temperature: float = Field(0.6, ge=0, le=2)
    max_tokens: int = Field(512, ge=16, le=8192)


class RuntimeContextSection(_Section):
    total_tokens: int = Field(16384, ge=2048)
    response_reserve_tokens: int = Field(1024, ge=128)
    summary_trigger_ratio: float = Field(0.8, gt=0, lt=1)


class VADSection(_Section):
    threshold: float = Field(0.5, gt=0, lt=1)
    silence_ms: int = Field(700, ge=100, le=5000)
    max_utterance_s: float = Field(15.0, gt=1, le=60)  # frase più lunga accettata
    no_speech_timeout_s: float = Field(5.0, gt=0.5, le=30)  # armato ma nessuno parla


class STTSection(_Section):
    engine: str = "parakeet"  # ADR-005: onnx-asr, CPU
    model: str = "nemo-parakeet-tdt-0.6b-v3"
    repo_id: str = "istupakov/parakeet-tdt-0.6b-v3-onnx"  # cache HF in app.models_dir/hf
    device: str = "cpu"
    vocabulary: list[str] = Field(default_factory=list)  # nomi propri, stanze, dispositivi
    vocabulary_threshold: float = Field(0.85, gt=0.5, le=1)


class TTSSection(_Section):
    engine: Literal["pocket", "kokoro"] = "pocket"
    voice: str = "giovanni"


class VoiceSection(_Section):
    enabled: bool = False
    input_device: str | None = None
    output_device: str | None = None
    wake_word: str = "hey_jarvis"
    wake_threshold: float = Field(0.4, gt=0, lt=1)
    follow_up_s: float = Field(5.0, ge=0)
    vad: VADSection = VADSection()
    stt: STTSection = STTSection()
    tts: TTSSection = TTSSection()


class MemorySection(_Section):
    enabled: bool = True
    db_path: Path = Path("data/memory.sqlite")


class SecuritySection(_Section):
    audit_db_path: Path = Path("data/audit.sqlite")
    confirm_timeout_s: float = Field(20.0, gt=0)
    l3_enabled: bool = False
    pin: SecretStr | None = None


class SkillsSection(_Section):
    enabled: list[str] = ["calc", "timer", "reminder", "system_info"]  # clock: ora nel contesto
    max_calls_per_turn: int = Field(5, ge=1, le=20)  # FR-TOOL-006
    decision_pass: bool = True  # ADR-009: prompt snello decide le chiamate


class ApiSection(_Section):
    host: str = "127.0.0.1"
    port: int = Field(8765, ge=1024, le=65535)
    token: SecretStr | None = None  # obbligatorio se `host` non è locale (FR-HUD-008)
    dev_origins: list[str] = Field(default_factory=list)  # es. http://localhost:5173 (Vite)


class IntegrationToggle(_Section):
    enabled: bool = False


class WebIntegration(IntegrationToggle):
    url: str = "http://127.0.0.1:8888"  # istanza SearXNG con il formato json attivo


class IntegrationsSection(_Section):
    home_assistant: IntegrationToggle = IntegrationToggle()
    calendar: IntegrationToggle = IntegrationToggle()
    email: IntegrationToggle = IntegrationToggle()
    web: WebIntegration = WebIntegration()


class JarvisConfig(BaseSettings):
    """Radice della configurazione. Usare `load()` invece del costruttore."""

    model_config = SettingsConfigDict(
        env_prefix="JARVIS__", env_nested_delimiter="__", extra="forbid", frozen=True
    )

    app: AppSection = AppSection()
    llm: LLMSection = LLMSection()
    runtime_context: RuntimeContextSection = RuntimeContextSection()
    voice: VoiceSection = VoiceSection()
    memory: MemorySection = MemorySection()
    security: SecuritySection = SecuritySection()
    skills: SkillsSection = SkillsSection()
    api: ApiSection = ApiSection()
    integrations: IntegrationsSection = IntegrationsSection()

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        # Priorità: variabili d'ambiente > .env > file YAML (passati come init).
        return env_settings, dotenv_settings, init_settings


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ConfigError(f"{path.name}: YAML non valido ({exc})") from exc
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ConfigError(f"{path.name}: la radice deve essere una mappa")
    return data


def _merge(base: dict[str, Any], over: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for key, value in over.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


def _to_config_error(exc: ValidationError) -> ConfigError:
    first = exc.errors()[0]
    key = ".".join(str(part) for part in first["loc"])
    msg = f"{key}: {first['msg']} (valore: {first.get('input')!r})"
    if len(exc.errors()) > 1:
        msg += f" e altri {len(exc.errors()) - 1} errori"
    return ConfigError(msg, key=key)


def load(config_dir: Path | None = None, *, env_file: Path | None = Path(".env")) -> JarvisConfig:
    """Carica e valida la configurazione; solleva `ConfigError` con il percorso della chiave."""
    base = config_dir or Path(os.environ.get(CONFIG_DIR_ENV, "config"))
    data = _merge(_read_yaml(base / "default.yaml"), _read_yaml(base / "local.yaml"))
    try:
        return JarvisConfig(_env_file=env_file, **data)
    except ValidationError as exc:
        raise _to_config_error(exc) from None
