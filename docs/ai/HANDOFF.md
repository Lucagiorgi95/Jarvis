# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #11 · Data: 2026-12-17 · Ruolo: CORE · Task: T-102 (EventBus)
Esito: ✅ completato

## Fatto
- `jarvis/core/bus.py`: EventBus con coda + task per sottoscrittore, overflow ordinato,
  eventi `droppable`, `ErrorOccurred` sugli handler che falliscono, `close()` che drena.
- 8 test (1 `slow`: 10.000 eventi < 1 s).

## Stato dei test
- `make check` verde: 109 passati (+ slow e llm fuori dal default).

## Da NON rifare
- structlog riserva la chiave `event`: usare `event_type=` nei log.

## Prossimo passo esatto
RUOLO=AI · TASK=T-104 · primo passo: leggere `docs/ai/tasks/T-104.md`.
