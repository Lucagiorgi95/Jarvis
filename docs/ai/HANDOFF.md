# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #5 · Data: 2026-12-17 · Ruolo: CORE · Task: T-003 (config e logging)
Esito: ✅ completato

## Fatto
- `jarvis/core/config.py`: sezioni app, llm, runtime_context, voice, memory, security, api,
  integrations (frozen, extra vietati). `load()`: default.yaml → local.yaml → .env → env.
- `jarvis/core/logging.py`: structlog su logging stdlib, console + JSONL rotante, livello per
  modulo, `redact_secrets` (parola intera, non oscura `max_tokens`).
- `jarvis/core/errors.py`: gerarchia di CONTRACTS §7 (anticipata da T-004 per `ConfigError`).
- `config/default.yaml` commentato, verificato uguale ai default del modello da un test.
- Fix: ruff non formatta più i `.md` (aveva riformattato CONTRACTS.md: ripristinato).

## In corso (checkpoint, una riga per passo completato)
- (niente in corso: sessione chiusa)

## Stato dei test
- `make check` verde: 22 test passati.

## Decisioni prese (se durature → ADR in DECISIONS.md)
- Priorità sorgenti: env > .env > YAML (pydantic-settings, `settings_customise_sources`).

## Problemi aperti / domande per l'utente
- Ex modelli dev `qwen4:35b` (~86 GB su C:): rimuoverli? (Inbox)

## File toccati
- jarvis/core/{config,logging,errors}.py, README.md; config/default.yaml; tests/core/*;
  pyproject.toml; docs/ai/{STATUS,BACKLOG,HANDOFF,REPO_MAP}.md; tasks/T-003.md

## Da NON rifare (vicoli ciechi già esplorati)
- `ruff format` tocca anche i blocchi Python nei Markdown: esclusi con `extend-exclude`.

## Prossimo passo esatto
RUOLO=ARCHITECT · TASK=T-004 · primo passo: leggere `docs/ai/tasks/T-004.md` e CONTRACTS.md.
