"""Smoke test: il pacchetto e tutti i moduli si importano."""

from __future__ import annotations

import importlib

import pytest
from typer.testing import CliRunner

import jarvis
from jarvis.cli import app

MODULES = ["core", "llm", "brain", "voice", "memory", "skills", "security", "api", "scheduler"]


def test_version_is_set() -> None:
    assert jarvis.__version__


@pytest.mark.parametrize("name", MODULES)
def test_module_imports(name: str) -> None:
    assert importlib.import_module(f"jarvis.{name}") is not None


def test_cli_version() -> None:
    result = CliRunner().invoke(app, ["version"])
    assert result.exit_code == 0
    assert jarvis.__version__ in result.output
