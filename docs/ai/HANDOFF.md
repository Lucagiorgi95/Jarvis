# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #3 · Data: 2026-12-17 · Ruolo: ARCHITECT · Task: T-008 (sviluppo con Claude Code)
Esito: ✅ completato

## Fatto
- Decisione dell'utente: da oggi sviluppa Claude Code, non più il modello locale → ADR-006.
- AGENTS.md §2 riscritto: niente soglie in token, chiusura a fine task / task fuori card /
  compattazioni ripetute; vietato portare in sessione dati personali di Jarvis.
- Aggiornati ENVIRONMENT, PROJECT_BRIEF, REQUIREMENTS (§2.2, NFR-RES-003 superato, §5.6,
  §6.2, rischi, App. A/B), T-005, STATUS, BACKLOG. Corretta l'incongruenza 300k/131k.
- `graphify-out/` in `.gitignore` (grafo di conoscenza locale, non versionato).

## In corso (checkpoint, una riga per passo completato)
- (niente in corso: sessione chiusa)

## Stato dei test
- Nessun test ancora (task di sola documentazione).

## Decisioni prese (se durature → ADR in DECISIONS.md)
- ADR-006 Accettato. Restano: memoria su file, una chat per task, bootstrap ≤ 12k, review separata.

## Problemi aperti / domande per l'utente
- Ex modelli dev `qwen4:35b` (~86 GB su C:): rimuoverli con `ollama rm`? (Inbox)
- Ollama: impostare flash attention e KV cache q8_0 prima di T-005 (vedi ENVIRONMENT).
- `python` resta l'alias del Store (usare `py`/`uv run`); `ctx_budget.py` richiede `PYTHONUTF8=1`.

## File toccati
- AGENTS.md, .gitignore, docs/REQUIREMENTS.md, docs/ai/{DECISIONS,ENVIRONMENT,PROJECT_BRIEF,
  STATUS,BACKLOG,HANDOFF}.md, docs/ai/tasks/{T-005,T-008}.md

## Da NON rifare (vicoli ciechi già esplorati)
- `nvidia-smi` non esiste (GPU AMD). La VRAM corretta si legge dal registro
  (`HardwareInformation.qwMemorySize`), non da Win32_VideoController (limitato a 4 GB).

## Prossimo passo esatto
RUOLO=DEVOPS · TASK=T-002 · primo passo: leggere `docs/ai/tasks/T-002.md`; usare il Makefile
(GNU Make 4.4.1 installato) per `make check`; includere il fix cp1252 di `ctx_budget.py`.
