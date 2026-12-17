# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #18 · Data: 2026-12-17 · Ruolo: VOICE · Task: T-201 (audio I/O)
Esito: ✅ completato

## Fatto
- `jarvis/voice/audio_io.py`: MicStream (callback PortAudio → event loop, coda con scarto
  del più vecchio), Speaker (coda di clip, stop in un blocco da 20 ms, callback di
  inizio/fine), PreRoll 1,5 s, resample lineare.
- 6 test con stream finti + 1 test `audio` reale (microfono e uscita, nulla salvato).
- pytest: filtrato il DeprecationWarning interno di sounddevice con NumPy 2.5.

## Stato dei test
- `make check` verde: 157 passati; `pytest -m audio tests/voice` verde sull'hardware reale.

## Prossimo passo esatto
RUOLO=VOICE · TASK=T-202 · primo passo: `jarvis/voice/wake.py` con openwakeword 0.4.
