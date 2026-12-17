# ENVIRONMENT — macchina di sviluppo e runtime
> Audit T-001 del 2026-12-17 (dati reali, solo lettura). Aggiornare se cambia l'hardware.

## Sistema
- Windows 10 Pro 22H2 (10.0.19045). Shell: PowerShell 5.1 + Git Bash.

## CPU / RAM
- AMD Ryzen 5 3600, 6 core / 12 thread (AVX2, niente AVX-512).
- RAM 16 GB (15,9 visibili); liberi durante l'audit: 2,8 GB.

## GPU
- AMD Radeon RX 6700, **10 GB VRAM**, driver 32.0.21045.35002. Nessuna GPU NVIDIA (niente CUDA).
- Ollama la usa via **Vulkan** (`library=Vulkan`, 10 GiB). ROCm non in uso (gfx1031).

## Disco
| Unità | Tipo | Libero |
|---|---|---|
| C: (repo, Ollama) | SSD SATA 480 GB | 99 GB |
| F:/G: | NVMe 2 TB + HDD 1 TB | 693 / 651 GB |
| E: | SSD 128 GB | 52 GB |

## Audio
- In: **RØDE NT-USB Mini** ("Microfono da tavolo"); RØDE Connect (endpoint virtuali).
- Out: cuffie NT-USB Mini, USB Speakers, monitor G27FC via HDMI.

## Software
| Strumento | Versione |
|---|---|
| Python | 3.12.3 tramite `py` (`python` = alias del Microsoft Store, inutilizzabile) |
| uv / node / git | 0.11.26 / 22.23.0 / 2.45.1 |
| Ollama | 0.40.23 · LM Studio CLI presente (server spento, nessun modello) |
| ripgrep / make | 16.0.0 / GNU Make 4.4.1 (winget, 2026-12-17) · llama-server assente |

## Server LLM e contesto
- Server Ollama: `OLLAMA_CONTEXT_LENGTH=0` (auto, **non impostato**), `FLASH_ATTENTION=false`,
  `KV_CACHE_TYPE` default (f16), `KEEP_ALIVE=-1` (i modelli non vengono mai scaricati).
- **Sviluppo: Claude Code (ADR-006), nessun modello di sviluppo locale.**
- Runtime di Jarvis (ADR-004): `qwen3.5:9b` via alias `jarvis-qwen3.5-9b-16k` (6,0 GB in VRAM,
  100% GPU). Prefill ~550 token/s, generazione ~44 token/s, TTFT a cache calda ~0,3 s. Ex modelli dev, non
  più usati: `qwen4:35b-uncensored-128k` (36 GB), `qwen4:35b-iq3-320k` e `qwen4-35b` (25 GB l'uno).

## Tier: **A — base**
GPU da 10 GB (fascia 8 GB, sotto i 16 GB del Tier B), RAM 16 GB (minimo del Tier A).
Runtime Jarvis: modello 7–9B Q4 interamente in VRAM (es. `qwen3.5:9b` con contesto 16k).
STT faster-whisper small su CPU, TTS Kokoro/Piper su CPU.
Con lo sviluppo fuori dalla macchina (ADR-006), VRAM e RAM sono tutte per il runtime.

## Problemi e raccomandazioni
1. ✅ Superato (ADR-006): il modello dev da 36 GB non serve più. I tre `qwen4:35b` occupano
   ~86 GB su C: (99 GB liberi): rimuoverli con `ollama rm` se non servono ad altro.
2. Runtime: contesto 16k impostato dal client (Appendice B); consigliati comunque
   `setx OLLAMA_FLASH_ATTENTION 1` e `setx OLLAMA_KV_CACHE_TYPE q8_0`.
3. `KEEP_ALIVE=-1` va bene per il runtime, ma tiene in VRAM ogni modello caricato: non
   lanciare gli ex modelli dev mentre Jarvis è in uso.
4. Senza CUDA faster-whisper (CTranslate2) gira solo su CPU: è un rischio di latenza.
   Valutare whisper.cpp con Vulkan nello spike T-005/T-006.
5. ✅ Installati ripgrep e make via winget (aprire una shell nuova per il PATH).
6. Disattivare l'alias Store di `python` (Impostazioni → Alias di esecuzione app) o usare `uv run`.
