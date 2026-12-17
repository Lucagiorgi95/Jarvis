# jarvis.voice
> Scheda modulo: ≤ 50 righe. Le altre sessioni leggono QUESTA invece del codice.

**Scopo.** Pipeline vocale: I/O audio, wake word, VAD, STT, TTS (motori: ADR-005).
**Stato.** in sviluppo — ultimo task: T-201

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
```

## Eventi
- Consuma: — (arrivano con T-202…T-207)
- Produce: — (`on_start`/`on_finish` dello Speaker diventeranno PlaybackStarted/Finished in T-207)

## Dipendenze
- interne: `jarvis.core` · esterne: sounddevice (MIT), numpy (BSD) — extra `voice`

## Misure (RØDE NT-USB Mini, MME, 2026-12-17)
- Microfono aperto: CPU ~0% di un core, 0 frame persi in 1 s. MME accetta 16 kHz in ingresso
  e 24 kHz in uscita senza resampling software.

## Limiti noti / TODO
- I callback PortAudio non loggano: i contatori `dropped`/`overflows` finiscono nel log a `stop()`.
