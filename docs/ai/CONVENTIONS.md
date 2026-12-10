# CONVENTIONS
> Leggere nel kickoff e in caso di dubbio. Le regole sono verificate da `make check`.

## Layout
```
jarvis/<modulo>/
  README.md        scheda modulo (template: docs/ai/templates/MODULE_README.md)
  __init__.py      esporta SOLO l'API pubblica
  <file>.py        ≤ 300 righe (limite rigido 400)
tests/<modulo>/    test_*.py speculari ai file
tests/fakes/       un fake per ogni Protocol di contracts.py
config/            default.yaml, integrations.yaml, permissions.yaml (+ .env per segreti)
```
Dipendenze ammesse tra pacchetti: tutti → `jarvis.core`; `jarvis.app` (composition root)
→ tutti. Nessun'altra freccia. Verificato con import-linter.

## Codice
- Python 3.12+, `from __future__ import annotations`, type hints ovunque.
- ruff (format + lint), mypy `--strict` su core/brain/security, standard sugli altri.
- Nomi: moduli `snake_case`, classi `PascalCase`, costanti `UPPER_CASE`, privati `_nome`.
- Async: nessuna chiamata bloccante nell'event loop; I/O e modelli in
  `asyncio.to_thread` o executor dedicato. Ogni `await` verso l'esterno ha un timeout.
- Errori: solo tipi di `jarvis.core.errors`; mai `except Exception: pass`.
- Log: `log = structlog.get_logger(__name__)`; eventi in snake_case
  (`log.info("stt_done", ms=212, turn_id=...)`). Mai testo dell'utente a livello INFO.
- Docstring: una riga per funzione pubblica; il "perché" nei commenti solo se non ovvio.
- Stringhe rivolte all'utente: italiano, centralizzate in `jarvis/brain/prompts/` o `i18n`.

## Test
- pytest + pytest-asyncio. Marker: `slow`, `gpu`, `audio`, `network`, `llm`
  (esclusi di default; `make test-all` li include).
- Ogni bug corretto aggiunge un test di regressione.
- Audio nei test: file WAV piccoli in `tests/data/` (≤ 5 s, 16 kHz mono).
- LLM nei test: `FakeLLM` con risposte registrate; eval reali in `evals/` con marker `llm`.

## Git
- Branch: `t-203-vad-endpointing`. Commit: Conventional Commits + ID del task
  (`fix(voice): clamp VAD threshold [T-203]`).
- Un task = un branch = un merge `--no-ff` dopo review approvata.
- Mai committare: modelli, `data/`, `.env`, audio dell'utente.

## Comandi standard (Makefile)
| Comando | Cosa fa |
|---|---|
| `make check` | ruff + mypy + import-linter + pytest (default) + ctx_budget |
| `make test-all` | include test lenti, audio, gpu, llm |
| `make map` | rigenera `docs/ai/REPO_MAP.md` |
| `make run` | avvia Jarvis con `config/default.yaml` |
| `make doctor` | `jarvis doctor` |

## Dipendenze
- Si aggiungono con `uv add`, motivandole nella task (licenza, peso, alternativa).
- Licenze: preferire MIT/BSD/Apache-2.0. GPL e licenze non commerciali solo con ADR.
