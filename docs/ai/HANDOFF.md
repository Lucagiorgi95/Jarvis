# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #22 · Data: 2026-12-17 · Ruolo: VOICE · Task: T-205 (TTS)
Esito: ✅ completato

## Fatto
- `jarvis/voice/clauses.py`: ClauseSplitter (fine frase seguita da spazio, virgola oltre 12 parole).
- `jarvis/voice/tts.py`: KokoroTTS (thread dedicato, 24 kHz) e SpeechWorker (delta →
  proposizioni → sintesi → sink in pipeline; SpeakRequest; CancelRequested/stop() svuota tutto;
  log `tts_first_audio` per turno). Hook `normalize` pronto per T-206.
- Reale: "Buongiorno, Signore." sintetizzata in 0,68 s (1,8 s di audio).

## Stato dei test
- `make check` verde: 181 passati.

## Prossimo passo esatto
RUOLO=AI · TASK=T-206 · primo passo: `jarvis/voice/normalize.py` (riusa `bench/audio_utils.number_to_words`).
