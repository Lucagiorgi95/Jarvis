"""Test della configurazione (FR-ADM-002)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from jarvis.core.config import JarvisConfig, load
from jarvis.core.errors import ConfigError

REPO_CONFIG = Path(__file__).resolve().parents[2] / "config"


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in list(os.environ):
        if name.startswith("JARVIS_"):
            monkeypatch.delenv(name)


def test_defaults_load_without_files(tmp_path: Path) -> None:
    cfg = load(tmp_path, env_file=None)
    assert cfg.llm.base_url.startswith("http://127.0.0.1")
    assert cfg.voice.vad.silence_ms == 700


def test_repo_default_yaml_matches_model_defaults() -> None:
    assert load(REPO_CONFIG, env_file=None) == JarvisConfig(_env_file=None)  # type: ignore[call-arg]


def test_local_yaml_overrides_default(tmp_path: Path) -> None:
    (tmp_path / "default.yaml").write_text("llm:\n  model: a\n  max_tokens: 100\n")
    (tmp_path / "local.yaml").write_text("llm:\n  model: b\n")
    cfg = load(tmp_path, env_file=None)
    assert cfg.llm.model == "b"
    assert cfg.llm.max_tokens == 100


def test_env_overrides_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "local.yaml").write_text("voice:\n  vad:\n    silence_ms: 900\n")
    monkeypatch.setenv("JARVIS__VOICE__VAD__SILENCE_MS", "1200")
    assert load(tmp_path, env_file=None).voice.vad.silence_ms == 1200


def test_secret_from_env_file(tmp_path: Path) -> None:
    env = tmp_path / ".env"
    env.write_text("JARVIS__LLM__API_KEY=sk-test-123\n")
    cfg = load(tmp_path, env_file=env)
    assert cfg.llm.api_key is not None
    assert cfg.llm.api_key.get_secret_value() == "sk-test-123"
    assert "sk-test-123" not in repr(cfg)


def test_invalid_value_reports_key_path(tmp_path: Path) -> None:
    (tmp_path / "local.yaml").write_text("voice:\n  vad:\n    silence_ms: -5\n")
    with pytest.raises(ConfigError) as err:
        load(tmp_path, env_file=None)
    assert err.value.key == "voice.vad.silence_ms"
    assert "voice.vad.silence_ms" in str(err.value)


def test_unknown_key_is_rejected(tmp_path: Path) -> None:
    (tmp_path / "local.yaml").write_text("llm:\n  modle: typo\n")
    with pytest.raises(ConfigError) as err:
        load(tmp_path, env_file=None)
    assert err.value.key == "llm.modle"


def test_broken_yaml_is_config_error(tmp_path: Path) -> None:
    (tmp_path / "local.yaml").write_text("llm: [unclosed\n")
    with pytest.raises(ConfigError):
        load(tmp_path, env_file=None)


def test_empty_log_file_disables_file_logging(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("JARVIS__APP__LOG_FILE", "")
    assert load(tmp_path, env_file=None).app.log_file is None
