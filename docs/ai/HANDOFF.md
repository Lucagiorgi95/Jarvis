# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #9 · Data: 2026-12-17 · Ruolo: DEVOPS · Task: T-007 (jarvis doctor)
Esito: ✅ completato — M0 chiusa (T-006 🟡 per i dati dell'utente)

## Fatto
- `jarvis/app_doctor.py` + `jarvis doctor`: 8 controlli paralleli con timeout, tabella
  ✅/⚠️/❌ con correzione, exit code 1 se c'è un ❌. Reale: tutto ✅ in 3,6 s.
- `scripts/setup_models.py`: pull + alias Ollama, Kokoro con SHA-256, Parakeet in cache HF.
- CLI: stdout/stderr forzati a UTF-8 (console Windows cp1252).
- Config: `app.models_dir`. mypy: override per librerie voce senza stub.

## Stato dei test
- `make check` verde: 92 test passati.

## Problemi aperti / domande per l'utente
- T-006: registrazioni e voti (Inbox). Ex modelli qwen4 ~86 GB (Inbox).

## Prossimo passo esatto
RUOLO=CORE · TASK=T-101 · primo passo: leggere `docs/ai/tasks/T-101.md`.
