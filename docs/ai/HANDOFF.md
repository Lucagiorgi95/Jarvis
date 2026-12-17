# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #4 · Data: 2026-12-17 · Ruolo: DEVOPS · Task: T-002 (scheletro repo e tooling)
Esito: ✅ completato

## Fatto
- `pyproject.toml` (uv_build, Python ≥ 3.12): dipendenze base pydantic, pydantic-settings,
  pyyaml, structlog, httpx, typer; dev: pytest(+asyncio, cov), ruff, mypy, import-linter,
  pre-commit, types-PyYAML. `uv.lock` committato.
- Pacchetto `jarvis/` con 9 moduli vuoti + README da template, `app.py`, `cli.py` (typer).
- import-linter: 3 contratti (moduli pari indipendenti, core isolato, solo app/cli importano tutto).
- `Makefile`: check, lint, format, type (mypy + `--strict` su core/brain/security), imports,
  test, test-all, cov, budget, map, run, doctor. `.pre-commit-config.yaml` con hook locali ruff.
- Fix cp1252 in `tools/ctx_budget.py` (stdout UTF-8).

## In corso (checkpoint, una riga per passo completato)
- (niente in corso: sessione chiusa)

## Stato dei test
- `make check` verde: 11 test passati. Import vietato voice→skills dimostrato BROKEN e rimosso.

## Decisioni prese (se durature → ADR in DECISIONS.md)
- Makefile con ricette semplici: GNU make su Windows le esegue con sh (Git Bash).
- mypy strict con una seconda invocazione mirata (le override per modulo non accettano `strict`).

## Problemi aperti / domande per l'utente
- Ex modelli dev `qwen4:35b` (~86 GB su C:): rimuoverli? (Inbox)
- `pre-commit install` non eseguito: lo attiva l'utente se vuole gli hook (`uv run pre-commit install`).

## File toccati
- pyproject.toml, uv.lock, Makefile, .pre-commit-config.yaml, .gitignore, jarvis/**, tests/test_smoke.py,
  tools/ctx_budget.py, tools/repo_map.py, docs/ai/{REPO_MAP,STATUS,BACKLOG,HANDOFF}.md, tasks/T-002.md

## Da NON rifare (vicoli ciechi già esplorati)
- Typer con un solo comando non crea sottocomandi: serve `@app.callback()`.

## Prossimo passo esatto
RUOLO=CORE · TASK=T-003 · primo passo: leggere `docs/ai/tasks/T-003.md`.
