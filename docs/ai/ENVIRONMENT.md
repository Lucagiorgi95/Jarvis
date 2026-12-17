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
| ripgrep / make / llama-server | **mancanti** |

## Server LLM e contesto
- Server Ollama: `OLLAMA_CONTEXT_LENGTH=0` (auto, **non impostato**), `FLASH_ATTENTION=false`,
  `KV_CACHE_TYPE` default (f16), `KEEP_ALIVE=-1` (i modelli non vengono mai scaricati).
- **Modello di sviluppo: `qwen4:35b-uncensored-128k` → contesto reale 131 072 token**
  (`num_ctx` nel Modelfile). Soglie AGENTS.md in percentuale: 🟡 ~43k · 🔴 ~65k.
- Altri modelli: `qwen4:35b-iq3-320k` (25 GB, 327 680 ctx), `qwen4-35b` (25 GB, 128k),
  `qwen3.5:9b` (6,6 GB) → candidato runtime di Jarvis.

## Tier: **A — base**
GPU da 10 GB (fascia 8 GB, sotto i 16 GB del Tier B), RAM 16 GB (minimo del Tier A).
Runtime Jarvis: modello 7–9B Q4 interamente in VRAM (es. `qwen3.5:9b` con contesto 16k).
STT faster-whisper small su CPU, TTS Kokoro/Piper su CPU.
**Non entra in memoria**: modello di sviluppo e runtime insieme; il modello dev da 36 GB
non entra nemmeno da solo (10 GB VRAM + 16 GB RAM).

## Problemi e raccomandazioni
1. Il modello di sviluppo (36 GB) supera VRAM+RAM: va in swap o mmap dal disco, quindi è
   lentissimo. Usare `qwen4:35b-iq3-320k`/`qwen4-35b` (25 GB, al limite) o un coder più piccolo.
2. Impostare il contesto in modo esplicito (Appendice B): `setx OLLAMA_CONTEXT_LENGTH 131072`,
   `setx OLLAMA_FLASH_ATTENTION 1`, `setx OLLAMA_KV_CACHE_TYPE q8_0`.
3. `KEEP_ALIVE=-1` blocca NFR-RES-003: prima di usare Jarvis, `ollama stop <modello-dev>`.
4. Senza CUDA faster-whisper (CTranslate2) gira solo su CPU: è un rischio di latenza.
   Valutare whisper.cpp con Vulkan nello spike T-005/T-006.
5. Installare: `winget install BurntSushi.ripgrep.MSVC` (indispensabile),
   `winget install ezwinports.make` (o target alternativi per `make check`).
6. Disattivare l'alias Store di `python` (Impostazioni → Alias di esecuzione app) o usare `uv run`.
