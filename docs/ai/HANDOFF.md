# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #21 · Data: 2026-12-17 · Ruolo: VOICE · Task: T-204 (STT)
Esito: ✅ completato

## Fatto
- `jarvis/voice/stt.py`: ParakeetSTT (onnx-asr da snapshot locale, nessuna rete a runtime,
  thread dedicato, warm-up) e SttWorker (SpeechEnded → TranscriptReady; errore → ErrorOccurred
  + trascrizione vuota). `vocabulary.py`: correzione per n-grammi (difflib, soglia 0,85).
- Config: `voice.stt.repo_id`, `vocabulary`, `vocabulary_threshold`.
- Reale (sintetico, 10 frasi): WER 3,7%, 0,27 s/frase; caricamento 7 s, prima inferenza +1 s.

## Da NON rifare
- `snapshot_download(local_files_only=True)` rifiuta lo snapshot parziale di onnx-asr:
  leggere `refs/main` della cache (`local_snapshot`).

## Stato dei test
- `make check` verde: 175 passati.

## Prossimo passo esatto
RUOLO=VOICE · TASK=T-205 · primo passo: `jarvis/voice/tts.py` con kokoro-onnx (vedi `bench/tts_bench.py`).
