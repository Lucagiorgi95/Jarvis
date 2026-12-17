# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #6 · Data: 2026-12-17 · Ruolo: ARCHITECT · Task: T-004 (contratti v1)
Esito: ✅ completato

## Fatto
- `jarvis/core/contracts.py` (tipi Frozen + 9 Protocol), `events.py` (21 eventi + EVENT_TYPES),
  `states.py` (AssistantState, TRANSITIONS, check_transition).
- `tests/fakes/`: un fake per Protocol; `conformance.py` verificato con mypy --strict
  (aggiunto a `make type`); dimostrato che un fake sbagliato fa fallire mypy.
- CONTRACTS.md → v1.0 congelata (sezione "Modifiche v0.9 → v1.0"). ADR-003 Accettato.

## In corso (checkpoint, una riga per passo completato)
- (niente in corso: sessione chiusa)

## Stato dei test
- `make check` verde: 88 test passati.

## Decisioni prese (se durature → ADR in DECISIONS.md)
- `stream_chat`/`synthesize` sono async generator (`def … -> AsyncIterator`).
- `PermissionGate.check(call, spec, ctx)`; `reset()` su wake word e VAD.

## Problemi aperti / domande per l'utente
- Ex modelli dev `qwen4:35b` (~86 GB su C:): rimuoverli? (Inbox)

## File toccati
- jarvis/core/{contracts,events,states}.py, README.md; tests/fakes/*; tests/core/test_{events,
  states,contracts}.py; tests/__init__.py; Makefile; docs/ai/{CONTRACTS,DECISIONS,STATUS,
  BACKLOG,HANDOFF,REPO_MAP}.md; tasks/T-004.md

## Prossimo passo esatto
RUOLO=AI · TASK=T-005 · primo passo: leggere `docs/ai/tasks/T-005.md`; verificare `ollama list`.
