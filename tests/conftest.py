"""Fixture comuni: isolamento dello stato globale tra i test."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
import structlog


@pytest.fixture(autouse=True)
def _reset_structlog() -> Iterator[None]:
    """Un test che configura il logging (es. la CLI) non deve lasciare structlog legato a uno
    stream che pytest poi chiude: i log successivi solleverebbero dentro i worker."""
    yield
    structlog.reset_defaults()
