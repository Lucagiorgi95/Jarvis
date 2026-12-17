# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #27 · Data: 2026-12-17 · Ruolo: VOICE · Task: T-209 (primo audio + stato continuo)
Esito: 🟡 parziale — stato ✅; latenza P50 1,59 s (budget 1,5) → T-210

## Fatto
- ClauseSplitter: primo pezzo corto (prima virgola ≥ 3 parole, o davanti a congiunzione o
  preposizione ≥ 5 parole); si riarma a ogni flush/reset.
- Kokoro warm-up con frase corta + lunga (la prima frase lunga costava 1,7 s).
- Orchestrator `voice_output=True`: resta THINKING fino a PlaybackStarted; PlaybackFinished
  senza audio (risposta vuota/errore TTS) → IDLE. SpeechWorker chiude sempre l'enunciato.
  `build_app(voice=True)` attiva follow-up e voice_output.
- Bench: 16 domande, percentili interpolati. Primo audio P50 1,59 s, P95 2,39 s (era 1,64/3,2).
- Escluse con misure: contesa con Ollama (nessuna), thread ONNX (3/6/12 identici).

## Problemi aperti
- Kokoro su CPU ~1 s per 10 parole: leva rimasta la GPU (T-210, nuova dipendenza → ADR).

## Stato dei test
- `make check` verde: 253 passati.

## Prossimo passo esatto
RUOLO=VOICE · TASK=T-210 · primo passo: venv di prova con onnxruntime-directml e Kokoro DML.
