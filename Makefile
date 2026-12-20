# Comandi standard (CONVENTIONS.md). Ricette semplici: funzionano con sh e con cmd.
.PHONY: check lint format type imports test test-all cov map run hud doctor budget

check: lint type imports test budget

lint:
	uv run ruff check .
	uv run ruff format --check .

format:
	uv run ruff format .
	uv run ruff check --fix .

type:
	uv run mypy
	uv run mypy --strict jarvis/core jarvis/brain jarvis/security tests/fakes

imports:
	uv run lint-imports

test:
	uv run pytest

test-all:
	uv run pytest -m ""

cov:
	uv run pytest --cov --cov-report=term-missing:skip-covered

budget:
	uv run python tools/ctx_budget.py --quiet

map:
	uv run python tools/repo_map.py

run:
	uv run jarvis run

hud:
	cd hud && npm run lint && npm test && npm run build

doctor:
	uv run jarvis doctor
