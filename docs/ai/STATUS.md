# STATUS
> Max 1,5k token. Aggiornato a fine di ogni sessione.

Ultimo aggiornamento: 2026-12-17 — sessione #25 (VOICE, T-207b)

## Milestone corrente
**M0 — Fondamenta** · completata (7/8 ✅; T-006 🟡 attende registrazioni dell'utente)
**M1 — Cervello testuale** · completata (8/8 ✅, review `docs/ai/reviews/M1.md`)
**M2 — Voce** · corrente · task completati 8/9 (T-201…T-207b ✅)

## Cosa funziona oggi
- Memoria di progetto e profilo utente (appellativo "Signore", integrazioni opt-in, TTS maschile).
- Ambiente misurato: `docs/ai/ENVIRONMENT.md` → **Tier A** (Ryzen 5 3600, 16 GB di RAM,
  RX 6700 10 GB via Vulkan, microfono RØDE NT-USB Mini).
- Sviluppo con Claude Code (ADR-006): il runtime resta locale, GPU tutta per Jarvis.
- Scheletro del repo: pacchetto `jarvis` (9 moduli vuoti), `make check` verde (ruff, mypy,
  import-linter con 3 contratti, pytest, ctx_budget), CLI `jarvis version`, REPO_MAP generata.
- Config tipizzata (`config/default.yaml` → local → .env → env) con `ConfigError` sul percorso;
  log structlog console + JSONL con rotazione e oscuramento dei segreti.
- Contratti v1.0 congelati: eventi, stati, Protocol, errori; fake per ogni Protocol. ADR-003 accettato.
- Modello runtime scelto con dati (ADR-004): qwen3.5:9b, thinking off, prompt append-only.
- Motori voce (ADR-005, provvisorio): STT Parakeet su CPU, TTS Kokoro im_nicola, wake word 0.4.
- `jarvis doctor` (3,6 s) e `scripts/setup_models.py` (idempotente, SHA-256). Ultimo doctor:
  `✅ Config · Python 3.12.3 · LLM jarvis-qwen3.5-9b-16k · num_ctx 16384 · GPU 100% VRAM ·
  audio RØDE NT-USB Mini · Kokoro + Parakeet · 97 GB liberi · porta 8765 libera`
- LLMClient OpenAI-compatibile: streaming, tool call, timeout, retry, cancellazione
  (`python -m jarvis.llm.smoke` reale: TTFT 546 ms).
- EventBus asyncio: ordine per sottoscrittore, isolamento errori, 10.000 eventi < 1 s.
- Orchestrator: turno testuale in streaming, cancellazione, ripiego su errore LLM.
- `jarvis run --voice` (T-207b): prova reale su wav sintetici OK, fine parlato → audio 3,1 s.
- Pipeline vocale con motori finti (T-207a): wake → STT → LLM → TTS, barge-in, follow-up, anti-eco.
- Normalizzatore italiano per il TTS + persona v2 con cifre (T-206, ADR-007).
- TTS Kokoro per proposizione (T-205): prima proposizione sintetizzata in 0,68 s.
- STT Parakeet offline (T-204): WER 3,7% sintetico, 0,27 s/frase, vocabolario personale.
- VAD Silero + endpointing (T-203): 0,5 ms/frame, fine frase a 700 ms di silenzio.
- Wake word "Hey Jarvis" (T-202): 2,2 ms/frame, cooldown 2 s, segnale sonoro originale.
- Audio I/O (T-201): microfono 16 kHz a CPU ~0%, altoparlante interrompibile in 20 ms.
- **`jarvis chat`** (e `jarvis run`): primo Jarvis usabile da terminale, streaming, /ctx /stato /reset.
- ContextManager append-only: TTFT reale 360–450 ms dal 2° turno (1° turno 1,0 s).
- Persona originale v1 (~560 token) + loader di prompt versionati; harness `evals/run.py` con 30 casi in `evals/m1/`.

## In lavorazione
- —

## Bloccanti e rischi aperti
| Rischio | Stato | Prossima azione |
|---|---|---|
| Latenza vocale su questo hardware | stima ~1,25 s (sintetico) | misurare end-to-end in M2 |
| Dati voce solo sintetici | aperto | l'utente registra frasi e wake word (Inbox) |
| Affidabilità del tool calling del modello runtime | 95% (bench T-005) | eval reali in M3 |
| GPU AMD senza CUDA: faster-whisper solo su CPU | nuovo | T-006: confronto con whisper.cpp Vulkan |
| Modello dev 36 GB > VRAM+RAM (26 GB): lento, in swap | ✅ superato | ADR-006: sviluppo con Claude Code |
| Prompt freddo lento (6k token = 17 s) | nuovo | riscaldamento all'avvio e dopo ogni riassunto (T-105) |
| Finestra dev reale 131k, non 300k | ✅ superato | ADR-006: soglie numeriche abolite |
| ripgrep e make mancanti | ✅ risolto | installati via winget |

## Metriche chiave (ultima misura)
| Metrica | Target | Ultimo valore |
|---|---|---|
| Fine parlato → primo audio (P50) | ≤ 1,5 s | stima 1,25 s (STT 0,3 + LLM 0,35 + TTS 0,6) |
| STT per frase (Parakeet, CPU) | — | ~0,28 s, WER 3,7% (sintetico) |
| TTS prima proposizione (Kokoro) | — | ~0,6–0,7 s |
| TTFT LLM, contesto 8k | ≤ 600 ms | ~345 ms a cache calda · 16,8 s a freddo |
| Selezione corretta degli strumenti | ≥ 95% | 95% (bench, 20 richieste) |
| Test verdi | 100% | 246/246 |
| Eval M1 (persona/onestà, `evals/run.py --suite m1`) | ≥ 90% | 93% (28/30 in 2 esecuzioni, persona v2; era 87–90%) |
| Copertura core/brain/security | ≥ 80% | n/d |

## Prossime sessioni
1. QA — T-208 benchmark end-to-end + ottimizzazione latenza
