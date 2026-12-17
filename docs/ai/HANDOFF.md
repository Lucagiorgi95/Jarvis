# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #25 · Data: 2026-12-17 · Ruolo: VOICE · Task: T-207b (composizione vocale)
Esito: ✅ completato (manca solo la prova al microfono dell'utente)

## Fatto
- `jarvis/voice/runtime.py`: `load_engines(cfg)` (Parakeet + Kokoro con warm-up, wake, VAD) e
  `VoiceRuntime` (mic/speaker veri o iniettati). `sources.py`: `frames_from_pcm` per test/bench.
- `jarvis/live.py`: sessione vocale con vista console (stato, "Lei ›", risposta); modelli
  caricati in un thread insieme al warm-up dell'LLM. `jarvis run [--voice/--text]`
  (default da `voice.enabled`). `build_app(follow_up=…)`.
- Prova reale (modelli veri + Ollama, wav sintetici "Hey Jarvis" + "Che ore sono?"):
  STT +157 ms, primo token +1,2 s, primo audio +3,1 s dalla fine del parlato.

## Problemi aperti
- Latenza: Kokoro impiega 1,6 s nel processo (0,9 s isolato) e la prima proposizione è
  l'intera frase → T-208 (profilo, prima proposizione più corta, thread ONNX).
- Prova al microfono: `uv run jarvis run --voice` (dire "Hey Jarvis, che ore sono?").

## Stato dei test
- `make check` verde: 246 passati.

## Prossimo passo esatto
RUOLO=QA · TASK=T-208 · primo passo: `bench/e2e_bench.py` con `frames_from_pcm` e marcatori.
