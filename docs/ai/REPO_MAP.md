# REPO MAP
> Generato da `tools/repo_map.py` il 2026-12-28 18:03 (dettaglio 0). Non modificare a mano.
> Formato: `file` (righe) — docstring; sotto, simboli pubblici.

## jarvis/
- `jarvis/__init__.py` (4) — J.A.R.V.I.S. Local: assistente personale vocale in italiano, 100% locale.
- `jarvis/app.py` (92) — Composition root: costruisce e collega i moduli. Unico punto che importa tutto.
- `jarvis/app_doctor.py` (238) — `jarvis doctor`: controlli indipendenti dell'ambiente, con suggerimento di correzione.
- `jarvis/chat.py` (140) — `jarvis chat`: chat da terminale con streaming.
- `jarvis/cli.py` (109) — Riga di comando `jarvis`.
- `jarvis/hud_app.py` (138) — `jarvis hud`: assistente + API + interfaccia nel browser, in un solo processo.
- `jarvis/live.py` (120) — Sessione vocale (`jarvis run --voice`): microfono → Jarvis → altoparlante, finché Ctrl+C.

## jarvis/api/
- `jarvis/api/__init__.py` (2) — jarvis.api: API locale FastAPI + WebSocket per l'HUD.
- `jarvis/api/access.py` (60) — Chi può parlare con l'API (FR-HUD-008, NFR-SEC-001).
- `jarvis/api/hub.py` (179) — Collegamenti WebSocket: eventi → browser, comandi del browser → bus.
- `jarvis/api/server.py` (174) — Applicazione FastAPI dell'HUD e server uvicorn nello stesso event loop di Jarvis.
- `jarvis/api/stats.py` (65) — Pannello sistema (FR-HUD-004): CPU, RAM, disco e modello caricato, letti ogni 2 s.
- `jarvis/api/view.py` (171) — Vista dell'assistente per l'HUD: riduce gli eventi del bus a uno stato serializzabile.

## jarvis/brain/
- `jarvis/brain/__init__.py` (2) — jarvis.brain: Persona, prompt versionati e ContextManager.
- `jarvis/brain/context_manager.py` (245) — ContextManager: costruisce i messaggi di ogni turno entro il budget runtime (ADR-004).
- `jarvis/brain/context_utils.py` (59) — Utilità del ContextManager: data in italiano, troncamento, stima dei messaggi.

## jarvis/brain/prompts/  ❌ manca README.md (scheda modulo)
- `jarvis/brain/prompts/__init__.py` (7) — Prompt versionati di Jarvis (persona, riassunto…).
- `jarvis/brain/prompts/capabilities.py` (33) — Elenco delle capacità reali per la persona (ADR-010): deriva dagli strumenti attivi.
- `jarvis/brain/prompts/loader.py` (48) — Prompt versionati: file Markdown con intestazione `version`, variabili `$nome`.

## jarvis/core/
- `jarvis/core/__init__.py` (2) — jarvis.core: Contratti, eventi, errori, config, logging, EventBus e Orchestrator.
- `jarvis/core/bus.py` (173) — EventBus asyncio in-process: publish non bloccante, una coda e un task per sottoscrittore.
- `jarvis/core/commands.py` (45) — Frasi che agiscono subito, senza passare dall'LLM: stop (FR-BRN-005) e privacy (FR-SEC-008).
- `jarvis/core/config.py` (208) — Configurazione tipizzata: default.yaml → local.yaml → variabili `JARVIS__SEZIONE__CHIAVE`.
- `jarvis/core/confirm.py` (140) — Conferme delle azioni L2/L3 (FR-SEC-002, T-303).
- `jarvis/core/contracts.py` (232) — Contratti v1.0 tra i moduli: tipi di dati immutabili e Protocol (CONTRACTS.md §2, §5, §6).
- `jarvis/core/errors.py` (40) — Gerarchia degli errori di Jarvis (CONTRACTS.md §7).
- `jarvis/core/events.py` (166) — Eventi dell'EventBus (CONTRACTS.md §3). Immutabili, serializzabili in JSON.
- `jarvis/core/grounding.py` (92) — Dati inventati (FR-BRN-007, T-306): un argomento indispensabile deve venire dall'utente.
- `jarvis/core/honesty.py` (99) — Filtro in streaming per la linea rossa "mai dichiarare un'azione senza ToolResult" (T-300).
- `jarvis/core/logging.py` (106) — Log strutturati: console leggibile + file JSON con rotazione, livello per modulo.
- `jarvis/core/orchestrator.py` (329) — Orchestrator: possiede lo stato dell'assistente e conduce il turno di dialogo.
- `jarvis/core/states.py` (48) — Stati dell'assistente e transizioni ammesse (CONTRACTS.md §4).
- `jarvis/core/tool_loop.py` (224) — Ciclo di un turno con strumenti (T-302): LLM → chiamate → risultati → LLM, max N chiamate.
- `jarvis/core/untrusted.py` (38) — Contenuti non fidati (FR-SEC-004, T-305): web, email, file, MCP arrivano al modello come dati.

## jarvis/llm/
- `jarvis/llm/__init__.py` (6) — jarvis.llm: client verso il server LLM locale (API compatibile OpenAI).
- `jarvis/llm/echo.py` (35) — EchoLLM: LLM finto per `jarvis chat --fake` (nessun server, risposta deterministica).
- `jarvis/llm/openai_compat.py` (264) — Client asincrono per server con API compatibile OpenAI (Ollama, llama.cpp, LM Studio, vLLM).
- `jarvis/llm/smoke.py` (41) — Prova reale del client: `uv run python -m jarvis.llm.smoke "Ciao, chi sei?"`.

## jarvis/memory/
- `jarvis/memory/__init__.py` (2) — jarvis.memory: Memoria a lungo termine.

## jarvis/scheduler/
- `jarvis/scheduler/__init__.py` (2) — jarvis.scheduler: Promemoria, routine e proattività (APScheduler).

## jarvis/security/
- `jarvis/security/__init__.py` (2) — jarvis.security: Permission Gate L0-L3, conferme, audit log, contenuti non fidati.
- `jarvis/security/audit.py` (99) — Audit log append-only delle azioni L1+ (FR-SEC-003, T-303).
- `jarvis/security/claims.py` (135) — Riconoscimento delle affermazioni d'azione in italiano (linea rossa, T-300).
- `jarvis/security/gate.py` (57) — Permission Gate (FR-SEC-001/002, T-303): regole nel codice, non nel prompt.

## jarvis/skills/
- `jarvis/skills/__init__.py` (2) — jarvis.skills: strumenti di Jarvis (skill interne e client MCP).
- `jarvis/skills/registry.py` (104) — Registro delle skill: discovery dei moduli in `jarvis/skills/builtin`, validazione all'avvio.
- `jarvis/skills/router.py` (140) — ToolRouter (T-302): quali strumenti offrire al modello ed esecuzione sicura delle chiamate.
- `jarvis/skills/schema.py` (76) — Sottoinsieme di JSON Schema usato dagli strumenti: validazione degli schemi (all'avvio) e
- `jarvis/skills/searxng.py` (61) — Avvia SearXNG su questo PC per la skill `web` (ADR-014).

## jarvis/skills/builtin/  ❌ manca README.md (scheda modulo)
- `jarvis/skills/builtin/__init__.py` (2) — Skill interne: un modulo per skill, con `create(cfg) -> Skill` (vedi `registry.py`).
- `jarvis/skills/builtin/calc.py` (116) — Skill `calc` (L0): aritmetica sicura con l'AST, mai `eval` (FR-TOOL-005).
- `jarvis/skills/builtin/clock.py` (47) — Skill `clock` (L0): data, ora e giorno della settimana (FR-TOOL-005).
- `jarvis/skills/builtin/ping.py` (34) — Skill d'esempio (L0): verifica che il percorso degli strumenti funzioni. Non attiva.
- `jarvis/skills/builtin/reminder.py` (176) — Skill `reminder` (L1): promemoria e sveglie a un orario o tra N minuti; avviso a voce.
- `jarvis/skills/builtin/system_info.py` (77) — Skill `system_info` (L0): CPU, memoria, disco e batteria del computer (psutil, BSD-3).
- `jarvis/skills/builtin/timer.py` (166) — Skill `timer` (L1): avvia, elenca e annulla timer; alla scadenza avvisa a voce (UAT-2).
- `jarvis/skills/builtin/web.py` (113) — Skill `web` (L1, opt-in): ricerca su internet tramite un'istanza SearXNG (T-503).

## jarvis/voice/
- `jarvis/voice/__init__.py` (2) — jarvis.voice: Pipeline vocale.
- `jarvis/voice/audio_io.py` (252) — I/O audio: microfono → `AudioFrame`, `AudioClip` → altoparlante, pre-roll.
- `jarvis/voice/clauses.py` (81) — Taglio in proposizioni del testo in streaming: il TTS parte alla prima proposizione.
- `jarvis/voice/normalize.py` (183) — Normalizzazione del testo per il TTS (FR-VOC-008, ADR-007).
- `jarvis/voice/numbers_it.py` (79) — Numeri interi in lettere, in italiano (0 – 999.999.999.999).
- `jarvis/voice/pipeline.py` (163) — Pipeline vocale: microfono → wake word / cattura della frase; barge-in e anti-eco.
- `jarvis/voice/pocket.py` (116) — TTS Pocket TTS (Kyutai, CPU): voce italiana naturale, audio in streaming (ADR-013).
- `jarvis/voice/runtime.py` (167) — Composizione della voce: motori reali (o finti) + microfono, altoparlante e worker.
- `jarvis/voice/sounds.py` (27) — Suoni di sistema generati in codice (nessun asset esterno né protetto da copyright).
- `jarvis/voice/sources.py` (32) — Sorgenti di frame alternative al microfono (file, test, benchmark).
- `jarvis/voice/stt.py` (129) — STT: Parakeet TDT 0.6B v3 via onnx-asr su CPU (ADR-005), solo file locali.
- `jarvis/voice/tts.py` (246) — TTS: Kokoro v1.0 (kokoro-onnx, CPU) e SpeechWorker che parla per proposizioni (ADR-005).
- `jarvis/voice/vad.py` (163) — VAD Silero (ONNX incluso in openwakeword) ed endpointing della frase dell'utente.
- `jarvis/voice/vocabulary.py` (40) — Correzione a posteriori della trascrizione con il vocabolario personale (FR-VOC-004).
- `jarvis/voice/wake.py` (93) — Wake word: openWakeWord (modelli ONNX inclusi nel pacchetto) + loop con soglia e cooldown.

## hud/src/ (file non Python)
- `hud/src/App.tsx` (161)
- `hud/src/components/Activity.tsx` (22)
- `hud/src/components/Composer.tsx` (79)
- `hud/src/components/Confirm.tsx` (66)
- `hud/src/components/Conversation.tsx` (41)
- `hud/src/components/Core.tsx` (87)
- `hud/src/components/Examples.tsx` (25)
- `hud/src/components/Exchange.tsx` (41)
- `hud/src/components/icons.tsx` (50)
- `hud/src/components/System.tsx` (77)
- `hud/src/core/connection.ts` (59)
- `hud/src/core/field.ts` (58)
- `hud/src/core/labels.ts` (71)
- `hud/src/core/paint.ts` (103)
- `hud/src/core/protocol.ts` (118)
- `hud/src/core/store.test.ts` (118)
- `hud/src/core/store.ts` (115)
- `hud/src/core/turn.ts` (21)
- `hud/src/core/useJarvis.ts` (47)
- `hud/src/main.tsx` (14)
- `hud/src/style.css` (160)

