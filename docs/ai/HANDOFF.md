# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #17 · Data: 2026-12-17 · Ruolo: ARCHITECT · Task: T-108 (chiusura M1)
Esito: ✅ completato — M1 chiusa, M2 pianificata

## Fatto
- `docs/ai/reviews/M1.md`: criteri di uscita M1 verificati (eval 26–27/30 sotto il 90%).
- ADR-007: l'LLM scrive cifre, il normalizzatore TTS le legge (T-206, con persona v2).
- Card T-201…T-208 allineate ad ADR-005 (Parakeet, Kokoro, openWakeWord 0.4, Silero
  incluso in openwakeword). Contratti v1.0 sufficienti per M2: nessun ADR di contratto.
- Inbox smistata (M2/M3/M9; ex modelli qwen4 ~86 GB: decide l'utente).

## Stato dei test
- `make check` verde: 151 passati.

## Prossimo passo esatto
RUOLO=VOICE · TASK=T-201 · primo passo: leggere `docs/ai/tasks/T-201.md` e la scheda voce.
