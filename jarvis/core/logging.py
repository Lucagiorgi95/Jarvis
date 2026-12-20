"""Log strutturati: console leggibile + file JSON con rotazione, livello per modulo.

Un processor oscura i segreti prima di qualsiasi output (FR-SEC-006).
"""

from __future__ import annotations

import logging
import logging.handlers
import re
from collections.abc import Mapping, MutableMapping
from pathlib import Path
from typing import Any

import structlog
from pydantic import SecretStr

REDACTED = "***"
# Nomi di chiave sensibili come parola intera tra underscore: `api_key`, `access_token`,
# `password`… ma non `max_tokens` o `prompt_tokens` (conteggi, non segreti).
_SECRET_KEY = re.compile(
    r"(^|_)(token|password|passwd|secret|key|apikey|pin|authorization)($|_)", re.IGNORECASE
)
_FILE_MAX_BYTES = 5 * 1024 * 1024
_FILE_BACKUPS = 5


def redact_value(key: str, value: Any) -> Any:
    """`***` se la chiave (anche annidata) è sensibile; usata da log e API."""
    if isinstance(value, SecretStr) or (_SECRET_KEY.search(key) and value is not None):
        return REDACTED
    if isinstance(value, Mapping):
        return {k: redact_value(str(k), v) for k, v in value.items()}
    return value


def redact_secrets(
    _logger: Any, _method: str, event_dict: MutableMapping[str, Any]
) -> MutableMapping[str, Any]:
    """Processor structlog: sostituisce con `***` i valori delle chiavi sensibili."""
    for key in list(event_dict):
        if key != "event":
            event_dict[key] = redact_value(key, event_dict[key])
    return event_dict


_SHARED: list[Any] = [
    structlog.contextvars.merge_contextvars,
    structlog.stdlib.add_logger_name,
    structlog.stdlib.add_log_level,
    structlog.processors.TimeStamper(fmt="iso", utc=True),
    redact_secrets,
]


def configure_logging(
    level: str = "INFO",
    *,
    module_levels: Mapping[str, str] | None = None,
    log_file: Path | None = None,
    console: bool = True,
) -> None:
    """Configura structlog sopra `logging`. Idempotente: si può richiamare."""
    root = logging.getLogger()
    for handler in list(root.handlers):
        root.removeHandler(handler)
        handler.close()
    # Librerie solo da WARNING: a DEBUG scrivono nel file il testo delle conversazioni.
    root.setLevel(logging.WARNING)

    if console:
        out = logging.StreamHandler()
        out.setLevel(level)
        out.setFormatter(_formatter(structlog.dev.ConsoleRenderer(colors=False)))
        root.addHandler(out)
    if log_file is not None:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        jsonl = logging.handlers.RotatingFileHandler(
            log_file, maxBytes=_FILE_MAX_BYTES, backupCount=_FILE_BACKUPS, encoding="utf-8"
        )
        jsonl.setLevel(logging.DEBUG)
        jsonl.setFormatter(_formatter(structlog.processors.JSONRenderer(ensure_ascii=False)))
        root.addHandler(jsonl)

    logging.getLogger("jarvis").setLevel(level)
    for name, lvl in (module_levels or {}).items():
        logging.getLogger(name).setLevel(lvl)

    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            *_SHARED,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=False,
    )


def _formatter(renderer: Any) -> structlog.stdlib.ProcessorFormatter:
    return structlog.stdlib.ProcessorFormatter(
        foreign_pre_chain=_SHARED,
        processors=[structlog.stdlib.ProcessorFormatter.remove_processors_meta, renderer],
    )
