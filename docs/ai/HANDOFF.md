# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #29 · Data: 2026-12-17 · Ruolo: CORE · Task: T-212 (stop a voce, nessun audio su disco)
Esito: ✅ completato

## Fatto
- Preparando la review M2: FR-BRN-005 e FR-SEC-009 (requisiti M2) non avevano verifica.
- `is_stop_command`: "Basta!", "Jarvis, stop", "annulla per favore", "lascia stare" →
  `CancelRequested` (audio fermato, turno annullato, nessuna chiamata all'LLM).
- Test di assenza di file audio dopo una sessione vocale completa.

## Stato dei test
- `make check` verde: 262 passati.

## Prossimo passo esatto
RUOLO=ARCHITECT · TASK=T-211 (chiusura M2) · primo passo: `docs/ai/reviews/M2.md`.
