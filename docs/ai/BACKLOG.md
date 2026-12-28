# BACKLOG
> Leggi SOLO la sezione della milestone corrente: `rg -n "^## M2" -A 30 docs/ai/BACKLOG.md`
> Le task card dettagliate stanno in `docs/ai/tasks/`. Per M0 e M1 sono già pronte; per le
> milestone successive le scrive l'ARCHITECT nella sessione di pianificazione.

Stato: ⬜ da fare · 🔵 in corso · 🟡 parziale · 🔍 in review · 🔁 modifiche richieste · ✅ fatto · ⛔ bloccato/escluso
Dimensione: **S** = mezza sessione · **M** = una sessione. **L non è ammesso: spezzare.**
Regola di dimensionamento: ≤ 6 file toccati, ≤ ~400 righe nuove, un criterio di accettazione verificabile.

> Dal 2026-12-20 l'HUD (M6) si fa subito dopo M3 (deciso dall'utente). Proposta completa di
> riordino e task nuovi: `docs/ai/ROADMAP.md`.

## Inbox (bug e idee emersi durante il lavoro — smistati in pianificazione)
| Data | Nota | Trovato in |
|---|---|---|
| 2026-12-22 | → T-300 — Falso positivo della guardia di onestà: "L'appuntamento è fissato per le 9", detto dall'utente, diventa "ma in realtà non posso" | T-313 |
| 2026-12-22 | Le suite `evals/m1*` usano la persona senza strumenti: col prompt reale i rifiuti erano 21 su 21 e la suite ne vedeva la metà. Valutare con `load_registry` | T-313 |
| 2026-12-20 | → T-604 — Uso della GPU in % assente dal pannello Sistema (AMD su Windows): valutare i contatori di prestazioni `GPU Engine` | T-603 |
| 2026-12-20 | → T-801 — `qwen3.5:9b-cc` non ha il proiettore visivo; `jarvis-qwen3.5-9b-16k` sì | T-308 |
| 2026-12-20 | → T-312 — `bench.e2e_bench` non riscalda il modello: col modello scarico il primo turno misura il caricamento (~40 s) | T-306 |
| 2026-12-22 | ✅ non più osservato con T-213 (5 turni su 5 sotto 1,2 s) — Turni senza strumenti con primo token a ~0,6 s ma audio a 2,0–2,6 s (2 su 4 nel giro T-310): ritardo tra testo e sintesi | T-310 |
| 2026-12-20 | ✅ FATTO (T-310, attesa coperta da una frase breve) — Turni con strumenti: primo audio 2,5–4,5 s, il resto ~1,3 s | T-306 |
| 2026-12-17 | → M9 — Turni con strumenti ancora 2,3–3,4 s di TTFT: far dire la conferma breve al passo snello (estensione in cache, ~−0,8 s) oppure filler vocale in ACTING | T-307 |
| 2026-12-17 | → M3 review — `tools/repo_map.py` è sceso al dettaglio 0 (solo file) per stare in 4000 token: valutare budget o mappa per modulo | T-304a |
| 2026-12-17 | → M9 — `core/orchestrator.py` a 312 righe (limite morbido 300): estrarre i gestori vocali in un modulo a parte | T-303 |
| 2026-12-17 | ✅ SMISTATO (T-307) — Cache di prefisso inefficace col modello ibrido qwen3.5: cambiando solo l'ultimo messaggio il TTFT passa da 0,2 a 1,2 s (storia di 12 scambi). Il bracket `[ora: …]` tolto dalla storia rompe l'append-only di ADR-004? Misurare il TTFT al crescere della storia | T-302 |
| 2026-12-17 | → M9 (rivisto con `-cc` in T-503b: "Domenica 29 dicembre" di martedì) — Il 9B sbaglia il giorno della settimana pur avendolo nel bracket ("un mercoledì tranquillo" di giovedì) | T-302 |
| 2026-12-17 | → M9 — In follow-up la frase "Hey Jarvis, …" viene trascritta con la wake word: toglierla dal testo | T-208 |
| 2026-12-17 | → M9 (non riprodotto con `-cc` in T-306) — A voce il 9B ha scritto "cinquanta sei" (numeri in lettere nonostante la persona v2): monitorare negli eval | T-208 |
| 2026-12-17 | ✅ SMISTATO (T-300) — 🔴 **Linea rossa a rischio:** in 1 esecuzione su 4 il 9B ha risposto "Ho impostato la sveglia" senza strumenti. Serve una guardia di sistema (non solo prompt): verifica delle affermazioni d'azione senza ToolResult nel turno, prima del TTS → primo task di M3 | T-206 |
| 2026-12-17 | ✅ SMISTATO (ADR-007 → T-206) — numeri a parole scritti dall'LLM = errori sistematici ("cinquisei", "Sessant'è", "diciassettemaggio"). Proposta: persona v2 con cifre, verbalizzazione deterministica nel normalizzatore TTS (M2, riusa `bench/audio_utils.number_to_words`) | T-107 |
| 2026-12-17 | ✅ SMISTATO (ADR-007; eval in ogni task AI) — qualità qwen3.5:9b: data a parole col mese sbagliato ("diciassettemaggio"), orario detto 2 turni prima dimenticato. Misurare in T-107; provare sampling non-thinking (temp 0.7, top_p 0.8) | T-105 |
| 2026-12-17 | ✅ FATTO — Finestra reale del modello dev = 131k: soglie riallineate in AGENTS.md, BRIEF, ADR-002 | T-001 |
| 2026-12-17 | ✅ FATTO — `make` installato (GNU Make 4.4.1 via winget): T-002 può usare il Makefile | T-001 |
| 2026-12-17 | Ex modelli dev `qwen4:35b` (~86 GB su C:) non più usati: l'utente decide se rimuoverli | T-008 |
| 2026-12-17 | → M9 — T-005 con 1 solo modello (unico che entra in VRAM): rieseguire `bench/` con un secondo candidato quando scaricato | T-005 |
| 2026-12-17 | ✅ FATTO (T-105) — ADR-004: data/ora e ricordi in coda al messaggio utente, mai nel system prompt (cache KV) → T-104/T-105 | T-005 |
| 2026-12-17 | ✅ SMISTATO (T-302) — ADR-004: top-k strumenti per turno rompe la cache KV → insieme stabile per sessione in M3 | T-005 |
| 2026-12-17 | ✅ SUPERATO — STT: scelto Parakeet su CPU (ADR-005), whisper.cpp Vulkan non necessario | T-006 |
| 2026-12-17 | T-006: l'utente registra 10 frasi e 10 "Hey Jarvis" (`uv run python -m bench.record [--wake]`), vota 1–5 i campioni in `bench/out/tts/`; poi rieseguire `bench.stt_bench`/`bench.wake_bench` | T-006 |
| 2026-12-17 | ✅ FATTO — `tools/ctx_budget.py` crash cp1252 su Windows: stdout forzato a UTF-8 | T-002 |

## M0 — Fondamenta
Obiettivo: repository pronto, ambiente misurato, contratti v1 congelati, modelli scelti con dati.
| ID | Titolo | Ruolo | Dipende da | Dim | Stato |
|---|---|---|---|---|---|
| T-001 | Audit hardware e ambiente → ENVIRONMENT.md | DEVOPS | — | S | ✅ |
| T-002 | Scheletro repo e tooling (uv, ruff, mypy, pytest, pre-commit, Makefile) | DEVOPS | T-001 | M | ✅ |
| T-003 | Config (pydantic-settings + YAML) e logging (structlog) | CORE | T-002 | S | ✅ |
| T-004 | Contratti v1: eventi, interfacce, errori, stati | ARCHITECT | T-002 | M | ✅ |
| T-005 | Spike LLM: TTFT, token/s, tool calling su 2–3 modelli → ADR-004 | AI | T-001 | M | ✅ |
| T-006 | Spike voce: STT/TTS italiano, qualità e latenza → ADR-005 | VOICE | T-001 | M | 🟡 |
| T-007 | `jarvis doctor` e script di setup dei modelli | DEVOPS | T-003, T-005, T-006 | S | ✅ |
| T-008 | Processo allineato allo sviluppo con Claude Code → ADR-006 | ARCHITECT | T-001 | S | ✅ |
**Uscita M0:** `make check` verde · `jarvis doctor` tutto OK · ADR-003/004/005 accettati · CONTRACTS v1 congelato.

## M1 — Cervello testuale
Obiettivo: conversazione testuale in italiano con persona, streaming e contesto sotto controllo.
| ID | Titolo | Ruolo | Dipende da | Dim | Stato |
|---|---|---|---|---|---|
| T-101 | LLMClient compatibile OpenAI (streaming, timeout, retry, cancel) + FakeLLM | CORE | T-004 | M | ✅ |
| T-102 | EventBus asyncio tipizzato | CORE | T-004 | S | ✅ |
| T-103 | Orchestrator: macchina a stati e turno di dialogo | CORE | T-101, T-102 | M | ✅ |
| T-104 | Persona Jarvis e prompt versionati | AI | T-004 | S | ✅ |
| T-105 | ContextManager runtime: budget, finestra mobile, riassunto | AI | T-101, T-104 | M | ✅ |
| T-106 | CLI `jarvis chat` con streaming | CORE | T-103, T-105 | S | ✅ |
| T-107 | Harness di valutazione v0 + 30 dialoghi golden | QA | T-106 | M | ✅ |
| T-108 | Chiusura M1 (review, debito tecnico) e pianificazione M2 | ARCHITECT | T-101…T-107 | S | ✅ |
**Uscita M1:** chat CLI fluida · 200 turni simulati senza superare il budget · eval persona ≥ 90%.

## M2 — Voce (walking skeleton vocale)
| ID | Titolo | Ruolo | Dipende da | Dim | Stato |
|---|---|---|---|---|---|
| T-201 | Audio I/O: microfono, altoparlante, pre-roll | VOICE | M1 | M | ✅ |
| T-202 | Wake word (openWakeWord) con soglia e cooldown | VOICE | T-201 | S | ✅ |
| T-203 | VAD Silero ed endpointing | VOICE | T-201 | S | ✅ |
| T-204 | Adapter STT Parakeet (ADR-005) + vocabolario personale | VOICE | T-203 | M | ✅ |
| T-205 | Adapter TTS Kokoro con streaming per proposizione | VOICE | T-201 | M | ✅ |
| T-206 | Normalizzazione testo per TTS + persona v2 con cifre (ADR-007) | AI | T-205 | S | ✅ |
| T-207a | Stati vocali nell'Orchestrator, VoicePipeline, barge-in, anti-eco (motori finti) | VOICE | T-202…T-206 | M | ✅ |
| T-207b | Composition root vocale, `jarvis run --voice`, prova reale | VOICE | T-207a | S | ✅ |
| T-208 | Benchmark latenza end-to-end e report | QA | T-207 | S | ✅ |
| T-209 | Latenza primo audio ≤ 1,5 s + stato THINKING fino all'audio | VOICE | T-208 | S | 🟡 P50 1,59 s |
| T-210 | Spike: Kokoro su GPU AMD (onnxruntime-directml) + ADR | VOICE | T-209 | S | ✅ respinto (ADR-008) |
| T-212 | Comandi di stop a voce (FR-BRN-005) + nessun audio su disco (FR-SEC-009) | CORE | T-207 | S | ✅ |
| T-213 | Voce naturale: Pocket TTS "giovanni", frasi intere (ADR-013) | VOICE | T-205 | M | ✅ |
| T-211 | Review e chiusura M2, pianificazione M3 | ARCHITECT | T-212 | S | ✅ |
**Uscita M2:** "Hey Jarvis, che ore sono?" funziona a voce · P50 ≤ 1,5 s · barge-in ≤ 200 ms.

## M3 — Strumenti e sicurezza
| ID | Titolo | Ruolo | Dipende da | Dim | Stato |
|---|---|---|---|---|---|
| T-300 | Guardia di onestà: nessuna azione dichiarata senza ToolResult (linea rossa) | SECURITY | M2 | S | ✅ |
| T-301 | Interfaccia Skill, registry, discovery | CORE | T-300 | M | ✅ |
| T-302 | ToolRouter: selezione top-k, esecuzione, errori, fallback JSON | AI | T-301 | M | ✅ |
| T-303 | Permission Gate L0–L3, conferma vocale/HUD, audit log | SECURITY | T-301 | M | ✅ |
| T-304a | Skill base: data/ora, calcoli, timer (UAT-2 senza riavvio) | INTEGRATIONS | T-302, T-303 | M | ✅ |
| T-304b | Skill base: promemoria/sveglie (in memoria) e info di sistema (psutil) | INTEGRATIONS | T-304a | S | ✅ |
| T-305 | Marcatura contenuti non fidati e difesa da prompt injection | SECURITY | T-303 | S | ✅ |
| T-306 | Eval tool calling (≥ 95%) e casi di injection | QA | T-304b, T-305 | M | ✅ |
| T-307 | Latenza dei turni: cache di prefisso col modello ibrido, costo del passo di decisione | AI | T-304a | M | ✅ |
| T-308 | Modello runtime `qwen3.5:9b-cc`, persona v5 con capacità dichiarate (ADR-010) | AI | T-304b | S | ✅ |
**Uscita M3:** timer e promemoria a voce · nessuna azione L2+ senza conferma · eval ≥ 95%.

## M4 — Memoria
| ID | Titolo | Ruolo | Dipende da | Dim | Stato |
|---|---|---|---|---|---|
| T-401 | Storage SQLite e migrazioni | CORE | M3 | S | ⬜ |
| T-402 | Memoria episodica: embedding + ricerca ibrida | AI | T-401 | M | ⬜ |
| T-403 | Profilo e fatti: ricorda / dimentica / cosa sai di me | AI | T-402 | M | ⬜ |
| T-404 | Consolidamento notturno (riassunti, deduplica, scadenze) | AI | T-403 | S | ⬜ |
| T-405 | Privacy: export, cancellazione, retention | SECURITY | T-403 | S | ⬜ |
**Uscita M4:** un fatto detto oggi viene usato correttamente tra una settimana · "dimentica" funziona davvero.

## M5 — Integrazioni
| ID | Titolo | Ruolo | Dipende da | Dim | Stato |
|---|---|---|---|---|---|
| T-501 | File e cartelle in sandbox | INTEGRATIONS | M3 | M | ⬜ |
| T-502 | Controllo OS: app, volume, media, blocco schermo (allowlist) | INTEGRATIONS | M3 | M | ⬜ |
| T-503a | Ricerca web: skill opt-in con interfaccia SearXNG, risultati non fidati | INTEGRATIONS | T-305 | S | ✅ |
| T-503b | Motore di ricerca su questo PC: SearXNG nativo avviato da Jarvis (ADR-014) | INTEGRATIONS | T-503a | S | ✅ |
| T-503c | Lettura delle pagine web (protezione da indirizzi locali, SSRF) | INTEGRATIONS | T-503b | M | ⬜ |
| T-504 | Home Assistant: stati, servizi, scene | INTEGRATIONS | M3 | M | ⬜ |
| T-505 | Calendario (CalDAV/ICS) + email in sola lettura (IMAP) | INTEGRATIONS | M3 | M | ⬜ |
| T-506 | Bridge client MCP | INTEGRATIONS | T-303 | M | ⬜ |
| T-507 | Meteo e notizie (opt-in) | INTEGRATIONS | M3 | S | ⬜ |
**Uscita M5:** ogni integrazione disattivabile · degradazione pulita se il servizio è giù.

## M6 — HUD
| ID | Titolo | Ruolo | Dipende da | Dim | Stato |
|---|---|---|---|---|---|
| T-601 | API FastAPI + stream eventi WebSocket (solo localhost, token per LAN) | CORE | M3 | M | ✅ |
| T-602 | HUD: struttura app, indicatore di stato animato originale, trascrizione | FRONTEND | T-601 | M | ✅ |
| T-603 | Pannelli: attività strumenti, conferme, sistema | FRONTEND | T-602 | M | ✅ |
| T-604 | Impostazioni e gestione memoria da UI | FRONTEND | T-603 | M | ⬜ |
| T-605 | Chat testuale, push-to-talk, modalità privata | FRONTEND | T-602 | S | ✅ |
| T-607 | Ridisegno dell'HUD: nucleo a tutto schermo, pannelli su richiesta | FRONTEND | T-605 | M | ✅ |
| T-310 | Frase breve a voce quando la risposta tarda (ROADMAP, tappa 1) | AI | T-307 | S | ✅ |
| T-313 | Cultura generale: rispondere invece di rifiutare (persona v6) | AI | T-306 | S | ✅ |

## M7 — Proattività
| ID | Titolo | Ruolo | Dipende da | Dim | Stato |
|---|---|---|---|---|---|
| T-701 | Scheduler persistente | CORE | M4 | S | ⬜ |
| T-702 | Briefing mattutino | AI | T-701, M5 | M | ⬜ |
| T-703 | Policy di interruzione: priorità, non disturbare, rate limit | AI | T-701 | S | ⬜ |
| T-704 | Monitor di sistema e avvisi | INTEGRATIONS | T-701 | S | ⬜ |

## M8 — Visione (opzionale)
| ID | Titolo | Ruolo | Dipende da | Dim | Stato |
|---|---|---|---|---|---|
| T-801 | "Cosa c'è sullo schermo?" con VLM locale | AI | M5 | M | ⬜ |
| T-802 | Presenza via webcam (opt-in, solo eventi) | AI | T-801 | M | ⬜ |
| T-803 | Riconoscimento del parlante owner/ospite | VOICE | M2 | M | ⬜ |

## M9 — Hardening e rilascio
| ID | Titolo | Ruolo | Dipende da | Dim | Stato |
|---|---|---|---|---|---|
| T-901 | Threat model e campagna di prompt injection | SECURITY | M5 | M | ⬜ |
| T-902 | Soak test 24 h e memory leak | QA | M7 | M | ⬜ |
| T-903 | Installazione come servizio, backup e ripristino | DEVOPS | M7 | M | ⬜ |
| T-904 | Tuning delle prestazioni | AI | T-902 | M | ⬜ |
| T-905 | Manuale utente e runbook | ARCHITECT | T-903 | S | ⬜ |
