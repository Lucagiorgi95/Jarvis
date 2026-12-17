# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #8 · Data: 2026-12-17 · Ruolo: VOICE · Task: T-006 (spike voce)
Esito: 🟡 parziale (scelte fatte su dati sintetici; mancano registrazioni e voti utente)

## Fatto
- Bench: `bench/tts_bench.py`, `stt_bench.py`, `wake_bench.py`, `record.py`, `audio_utils.py`,
  frasi `bench/phrases_it.txt`. Risultati: `bench/results/voice_2026-12-17.md`.
- ADR-005 Accettato provvisorio: STT Parakeet TDT v3 (onnx-asr, CPU fp32, ~0,28 s, WER 3,7%),
  TTS Kokoro im_nicola per proposizione (~0,6 s), wake word openWakeWord hey_jarvis 0.4.
- Extra: `voice` (motori scelti + sounddevice), `bench` (faster-whisper, piper-tts GPL).
- Config: `voice.stt` = parakeet, `voice.wake_threshold` = 0.4.

## Stato dei test
- `make check` verde. Bench eseguiti sulla macchina reale (CPU).

## Problemi aperti / domande per l'utente
- Registrare: `uv run python -m bench.record` e `uv run python -m bench.record --wake`;
  votare 1–5 i WAV in `bench/out/tts/`. Poi rieseguire stt_bench e wake_bench.
- Licenze: modello hey_jarvis CC BY-NC-SA (solo uso personale); Parakeet CC-BY (attribuzione).

## Da NON rifare
- Whisper su CPU: troppo lento. Parakeet int8 di onnx-asr: output inutilizzabile.
- openwakeword ≥ 0.5 non si installa su Windows/Py3.12 (tflite-runtime).

## Prossimo passo esatto
RUOLO=DEVOPS · TASK=T-007 · primo passo: leggere `docs/ai/tasks/T-007.md`.
