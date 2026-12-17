# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #19 · Data: 2026-12-17 · Ruolo: VOICE · Task: T-202 (wake word)
Esito: ✅ completato

## Fatto
- `jarvis/voice/wake.py`: OpenWakeWordDetector (hey_jarvis ONNX incluso) e WakeLoop (thread
  dedicato, soglia, cooldown 2 s, reset, `WakeWordDetected`, latenza nel log).
- `jarvis/voice/sounds.py`: chime generato in codice.
- Test: 5 con detector finto + 1 `slow` sul modello reale (7/8 sintetici a 0,4, 0 falsi positivi).

## Da NON rifare
- openWakeWord vuole contesto: in test aggiungere 1 s di silenzio prima/dopo (come lo stream reale).

## Stato dei test
- `make check` verde: 162 passati.

## Prossimo passo esatto
RUOLO=VOICE · TASK=T-203 · primo passo: `jarvis/voice/vad.py` con `silero_vad.onnx` di openwakeword.
