# jarvis.voice
> Scheda modulo: ≤ 50 righe. Le altre sessioni leggono QUESTA invece del codice.

**Scopo.** Pipeline vocale: I/O audio, wake word, VAD, STT, TTS (motori: ADR-005).
**Stato.** in sviluppo — ultimo task: T-213
## API pubblica
```python
# audio_io.py — sounddevice, backend iniettabile (stream_factory) per i test
MicStream(*, device=None, queue_size=64, stream_factory=None)  # 16 kHz int16, frame 80 ms
    start(); stop(); read() -> AudioFrame; async for; dropped; overflows
Speaker(*, device=None, sample_rate=24000, block_ms=20, on_start=None, on_finish=None, on_level=None)
    start(); aclose(); play(clip); stop(); wait_done(); playing · PreRoll, resample, chime
# wake.py — openWakeWord 0.4 hey_jarvis, ~2,2 ms/frame; OpenWakeWordDetector(wake_word)
WakeLoop(detector, bus, *, threshold=0.4, cooldown_s=2.0).feed(frame) -> bool; active
# vad.py — Silero v4 (ONNX di openwakeword), ~0,5 ms/frame; SileroVAD(model_path=None)
Endpointer(vad, bus, *, threshold=0.5, silence_ms=700, max_utterance_s=15, no_speech_timeout_s=5)
    arm(preroll=None); disarm(); feed(frame) -> EndpointState (idle|waiting|speech|ended|timeout)
# stt.py — Parakeet TDT 0.6B v3 (onnx-asr, CPU), solo file locali
ParakeetSTT(model, snapshot, *, vocabulary=None).warm_up()/transcribe(clip)   # STTEngine
SttWorker(engine, bus).start()/stop()   # SpeechEnded → TranscriptReady (anche vuoto)
local_snapshot(cache_dir, repo_id) -> Path · apply_vocabulary(text, vocab, 0.85) -> str
# pocket.py — Pocket TTS italian_24l int8, voce giovanni (CPU, 24 kHz): primo suono ~0,2 s (ADR-013)
PocketTTS(model_dir, *, threads=2).warm_up(voice)   # TTSEngine in streaming, solo file locali
# tts.py — KokoroTTS(model_dir, *, lang="it", speed=1.0): alternativa, un clip per testo
SpeechWorker(engine, sink, bus, *, voice, normalize=str.strip, splitter=None, fillers=(),
    filler_after_s=0.8).start()/aclose()/say(t)/stop()   # frase breve se il testo tarda (T-310)
ClauseSplitter().feed/flush/reset   # 1° pezzo corto (T-209); .whole_sentences() per Pocket
# normalize.py / numbers_it.py — testo per il TTS (ADR-007), funzioni pure
normalize_it(text) -> str   # numeri, orari, date, €, %, unità, ordinali, sigle; via markdown/URL/emoji
number_to_words(n) -> str   # 0 – 999 miliardi: "ventitré", "centotto", "duemilaventisei"
# pipeline.py — frame → wake word, pulsante o cattura; barge-in; anti-eco; modalità privata
VoicePipeline(bus, frames, wake, endpointer, *, chime=None, follow_up_s=0, deaf_s=0.3).process(f)
# runtime.py — composizione; sources.py: frames_from_pcm(pcm, realtime=True) per test/benchmark
load_engines(cfg) -> VoiceEngines (bloccante, ~9 s con warm-up) · VoiceRuntime(cfg, bus, engines,
    *, frames=None, sink=None).start()/aclose()   # None = microfono / altoparlante veri
```
## Eventi
- Consuma: `SpeechEnded`, delta/messaggi, `SpeakRequest`, `CancelRequested`, `BargeIn`, `StateChanged`,
  `ListenRequested`, `PrivacyChanged`, `UserTextInput`, `ConfirmationResolved`.
- Produce: `WakeWordDetected`, `Speech*`, `TranscriptReady`, `BargeIn`, `Playback*`, `AudioLevel`.

## Dipendenze
- `jarvis.core`; extra `voice` (sounddevice, onnxruntime, openwakeword, onnx-asr, pocket-tts, kokoro-onnx).
  Parakeet © NVIDIA e Pocket TTS © Kyutai: CC BY 4.0; hey_jarvis CC BY-NC-SA 4.0 (uso personale).

## Limiti noti / TODO
- STT WER 3,7% sintetico, 0,27 s/frase. Wake word 7/8 a 0,4: da tarare sull'utente (T-006).
- e2e (`bench.e2e_bench`): primo audio P50 1,03 s. RAM di Pocket TTS ~1,3 GB. La wake word
  riceve tutti i frame anche da inattiva (openWakeWord non svuota le feature con reset).
