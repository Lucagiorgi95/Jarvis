# Archivio STATUS — "Cosa funziona" fino a T-212 (2026-12-17)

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
- "Basta" / "stop" / "annulla" a voce fermano tutto senza turno LLM (T-212).
- Primo pezzo corto + stato continuo a voce (T-209): primo audio P50 1,59 s, P95 2,39 s.
- Benchmark e2e ripetibile (T-208): `python -m bench.e2e_bench`; corretto falso barge-in.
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
