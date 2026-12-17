# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #20 · Data: 2026-12-17 · Ruolo: VOICE · Task: T-203 (VAD)
Esito: ✅ completato

## Fatto
- `jarvis/voice/vad.py`: SileroVAD (onnxruntime, 1 thread, stato h/c) ed Endpointer
  (avvio dopo 2 frame di parlato, isteresi, pre-roll interno 320 ms, fine a 700 ms di
  silenzio o 15 s, timeout 5 s senza parlato, silenzio finale tagliato a 240 ms).
- Config: `voice.vad.max_utterance_s`, `voice.vad.no_speech_timeout_s`.
- Test: 5 con VAD finto + 1 `slow` con Silero reale su frase sintetica.

## Stato dei test
- `make check` verde: 167 passati.

## Prossimo passo esatto
RUOLO=VOICE · TASK=T-204 · primo passo: `jarvis/voice/stt.py` con onnx-asr (vedi `bench/stt_bench.py`).
