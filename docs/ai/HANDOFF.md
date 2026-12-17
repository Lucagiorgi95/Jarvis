# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #13 · Data: 2026-12-17 · Ruolo: CORE · Task: T-103 (Orchestrator)
Esito: ✅ completato

## Fatto
- `jarvis/core/orchestrator.py`: stati IDLE↔THINKING, un turno attivo (nuovo input annulla
  il precedente o viene ignorato, configurabile), latenze per turno nei log,
  errore LLM → ErrorOccurred + ripiego italiano, cancellazione senza salvataggi parziali.
- 6 test con bus reale e FakeLLM/SlowLLM/BrokenLLM.

## Stato dei test
- `make check` verde: 121 passati.

## Prossimo passo esatto
RUOLO=AI · TASK=T-105 · primo passo: `jarvis/brain/context_manager.py` append-only (ADR-004).
