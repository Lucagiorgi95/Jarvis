# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #24 · Data: 2026-12-17 · Ruolo: VOICE · Task: T-207a (pipeline vocale)
Esito: ✅ completato (T-207 diviso in T-207a ✅ e T-207b ⬜)

## Fatto
- Orchestrator: stati vocali guidati dagli eventi (LISTENING, TRANSCRIBING, SPEAKING,
  FOLLOW_UP), BargeIn, fine stream che resta in SPEAKING finché c'è audio; `follow_up`.
- SpeechWorker: PlaybackStarted/Finished con marcatore di fine enunciato; BargeIn → stop.
- `jarvis/voice/pipeline.py`: VoicePipeline (wake word o cattura, barge-in senza chime,
  anti-eco half-duplex con finestra sorda di 300 ms). Endpointer: `arm(timeout_s=…)`.
- 5 test d'integrazione con motori finti: domanda/risposta, barge-in, nessuna eco
  trascritta mentre parla, timeout senza parlato, follow-up senza wake word.

## Stato dei test
- `make check` verde: 245 passati.

## Prossimo passo esatto
RUOLO=VOICE · TASK=T-207b · primo passo: `jarvis/voice/runtime.py` con `build_voice(cfg, bus)`.
