# jarvis.voice
> Scheda modulo: ≤ 50 righe. Le altre sessioni leggono QUESTA invece del codice.

**Scopo.** Pipeline vocale: I/O audio, wake word, VAD, STT, TTS (motori: ADR-005).
**Stato.** in sviluppo — ultimo task: T-204

## API pubblica
```python
# audio_io.py — sounddevice (extra `voice`), backend iniettabile con stream_factory
class MicStream(*, device=None, queue_size=64, stream_factory=None, clock=time.monotonic)
    async def start(); async def stop(); async def read() -> AudioFrame; async for f in mic
    dropped: int; overflows: int          # 16 kHz mono int16, FRAME_SAMPLES (80 ms)
class Speaker(*, device=None, sample_rate=24000, block_ms=20, stream_factory=None,
              on_start=None, on_finish=None)
    async def start(); async def aclose(); def play(clip); def stop(); async def wait_done()
    playing: bool                         # stop() → silenzio dal blocco successivo (20 ms)
class PreRoll(seconds=1.5): push(frame); snapshot() -> list[AudioFrame]; clear()
def resample(pcm: bytes, src_rate, dst_rate) -> np.ndarray   # lineare, int16
# wake.py — openWakeWord 0.4, modello hey_jarvis (CC BY-NC-SA: solo uso personale)
class OpenWakeWordDetector(wake_word="hey_jarvis")   # WakeWordDetector, ~2,2 ms/frame CPU
class WakeLoop(detector, bus, *, threshold=0.4, cooldown_s=2.0, on_detect=None)
    async def feed(frame) -> bool; active: bool; close()   # score in thread dedicato
# vad.py — Silero v4 (ONNX di openwakeword), ~0,5 ms/frame
class SileroVAD(model_path=None, chunk=640)                # VoiceActivityDetector
class Endpointer(vad, bus, *, threshold=0.5, silence_ms=700, max_utterance_s=15,
                 no_speech_timeout_s=5, start_frames=2, lead_frames=4, tail_ms=240)
    def arm(preroll=None); def disarm(); async def feed(frame) -> EndpointState; close()
# EndpointState: idle · waiting · speech · ended (SpeechEnded) · timeout
# stt.py — Parakeet TDT 0.6B v3 (onnx-asr, CPU), solo file locali: WER 3,7%, 0,27 s/frase
class ParakeetSTT(model, snapshot, *, vocabulary=None, vocabulary_threshold=0.85)  # STTEngine
    def warm_up(); async def transcribe(clip, *, language="it", hint=None); close()
class SttWorker(engine, bus).start()/stop()   # SpeechEnded → TranscriptReady (anche vuoto)
def local_snapshot(cache_dir, repo_id) -> Path  # ConfigError se manca: scripts/setup_models.py
def apply_vocabulary(text, vocabulary, threshold=0.85) -> str   # vocabulary.py
# sounds.py
def chime(sample_rate=24000, volume=0.25) -> AudioClip    # 2 note, ~150 ms, generato in codice
```

## Eventi
- Consuma: — (i frame arrivano da MicStream via `WakeLoop.feed`)
- Consuma: `SpeechEnded` (SttWorker)
- Produce: `WakeWordDetected(score)`, `SpeechStarted`, `SpeechEnded(clip)`, `TranscriptReady` (`on_start`/`on_finish` dello Speaker diventeranno PlaybackStarted/Finished in T-207)

## Dipendenze
- interne: `jarvis.core` · esterne (extra `voice`): sounddevice, numpy, onnxruntime, openwakeword, onnx-asr
- Modelli: Parakeet TDT v3 © NVIDIA, CC BY 4.0 · hey_jarvis CC BY-NC-SA 4.0 (uso personale)

## Misure (RØDE NT-USB Mini, MME, 2026-12-17)
- Microfono aperto: CPU ~0% di un core, 0 frame persi in 1 s. MME accetta 16 kHz in ingresso
  e 24 kHz in uscita senza resampling software.

## Limiti noti / TODO
- Wake word sintetica: 7/8 a soglia 0,4 (8/8 a 0,3). Soglia da tarare sulla voce dell'utente (T-006).
- I callback PortAudio non loggano: i contatori `dropped`/`overflows` finiscono nel log a `stop()`.
