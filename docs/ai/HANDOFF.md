# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #28 · Data: 2026-12-17 · Ruolo: VOICE · Task: T-210 (spike Kokoro su GPU)
Esito: ✅ completato — esito negativo, ADR-008

## Fatto
- Venv di prova separato con onnxruntime-directml 1.24.4: Kokoro su DML fallisce sul nodo
  ConvTranspose del decoder F0 (anche senza ottimizzazioni del grafo).
- Misure CPU: 5/10/20 parole = 0,67/1,0/2,3 s, invariate con Ollama in generazione.
- ADR-008: Kokoro resta su CPU; leve di latenza spostate a M9 (endpointing adattivo, TTS).
- Nessuna modifica al codice né alle dipendenze del progetto.

## Problemi aperti
- NFR-PERF-001 a −90 ms dal budget (P50 1,59 s): rischio in STATUS.

## Stato dei test
- `make check` verde (nessun cambio di codice).

## Prossimo passo esatto
RUOLO=ARCHITECT · TASK=T-211 (chiusura M2) · primo passo: review M2 in `docs/ai/reviews/M2.md`.
