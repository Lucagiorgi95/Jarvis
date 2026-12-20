"""Test dei log strutturati e dell'oscuramento dei segreti (FR-ADM-005, FR-SEC-006)."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import structlog
from pydantic import SecretStr

from jarvis.core.logging import REDACTED, configure_logging, redact_secrets


def test_redacts_sensitive_keys_but_not_counters() -> None:
    event = {
        "event": "llm_request",
        "api_key": "sk-1",
        "access_token": "abc",
        "password": "pw",
        "max_tokens": 512,
        "prompt_tokens": 80,
        "headers": {"Authorization": "Bearer x", "accept": "json"},
        "cfg": SecretStr("hidden"),
    }
    out = redact_secrets(None, "info", event)
    assert out["api_key"] == out["access_token"] == out["password"] == REDACTED
    assert out["cfg"] == REDACTED
    assert out["headers"] == {"Authorization": REDACTED, "accept": "json"}
    assert out["max_tokens"] == 512
    assert out["prompt_tokens"] == 80


def test_file_log_is_json_and_has_no_secrets(tmp_path: Path) -> None:
    log_file = tmp_path / "logs" / "jarvis.jsonl"
    configure_logging("INFO", log_file=log_file, console=False)
    log = structlog.get_logger("jarvis.test")
    log.info("llm_call", token="super-secret-value", turn_id="t1", ms=120)
    line = log_file.read_text(encoding="utf-8").strip().splitlines()[-1]
    record = json.loads(line)
    assert record["event"] == "llm_call"
    assert record["turn_id"] == "t1"
    assert record["level"] == "info"
    assert "super-secret-value" not in line


def test_module_level_filters_debug(tmp_path: Path) -> None:
    log_file = tmp_path / "j.jsonl"
    configure_logging(
        "INFO", module_levels={"jarvis.voice": "DEBUG"}, log_file=log_file, console=False
    )
    structlog.get_logger("jarvis.brain").debug("hidden_event")
    structlog.get_logger("jarvis.voice").debug("visible_event")
    text = log_file.read_text(encoding="utf-8")
    assert "visible_event" in text
    assert "hidden_event" not in text


def test_library_debug_logs_never_reach_the_file(tmp_path: Path) -> None:
    """uvicorn, httpx e openai a DEBUG scrivono il testo delle conversazioni."""
    log_file = tmp_path / "j.jsonl"
    configure_logging("DEBUG", log_file=log_file, console=False)
    logging.getLogger("uvicorn.error").debug('> TEXT \'{"text": "segreto"}\'')
    logging.getLogger("openai._base_client").info("segreto")
    logging.getLogger("uvicorn.error").warning("porta lenta")
    written = log_file.read_text(encoding="utf-8")
    assert "segreto" not in written and "porta lenta" in written
