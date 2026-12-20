# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #38 · Data: 2026-12-20 · Ruoli: AI, SECURITY, QA, ARCHITECT · Task: T-308, T-305, T-306
Esito: ✅ M3 chiusa

## Fatto
- Modello runtime `jarvis-qwen3.5-9b-cc-16k` (ADR-010), persona v5.
- Contenuti esterni delimitati, 20 casi di injection; dati inventati bloccati (ADR-011).
- Eval M3: `uv run python -m evals.run_tools`.

## In corso
- M6 (HUD): T-601 API e WebSocket.

## Prossimo passo esatto
RUOLO=CORE · TASK=T-601 · API FastAPI + WebSocket, poi T-602 (HUD).
