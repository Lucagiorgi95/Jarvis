# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #30 · Data: 2026-12-17 · Ruolo: ARCHITECT · Task: T-211 (chiusura M2)
Esito: ✅ completato — M2 chiusa con 1 criterio 🟡 (latenza −90 ms, ADR-008)

## Fatto
- `docs/ai/reviews/M2.md`: criteri di uscita, 7 problemi con decisione, note.
- Pianificazione M3: card T-300…T-306; T-300 (guardia di onestà) è la prima, per la
  violazione di linea rossa vista in M1/M2.
- Inbox smistata: wake word nel testo → M9; numeri in lettere → T-306; top-k → T-302.

## Decisioni da ricordare in M3
- Strumenti: insieme stabile per sessione (cache KV, ADR-004); top-k solo oltre 12.
- `ContextBuilder.record` non salva i messaggi `tool`: probabile ADR in T-302.

## Stato dei test
- `make check` verde: 262 passati.

## Prossimo passo esatto
RUOLO=SECURITY · TASK=T-300 · primo passo: `jarvis/security/claims.py` + 30 frasi di test.
