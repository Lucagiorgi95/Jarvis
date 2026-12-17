# PROJECT BRIEF — J.A.R.V.I.S. Local
> Max 1,5k token. Cambia solo con un ADR o nella sessione di kickoff.

## Visione
Assistente personale vocale in italiano, sempre in ascolto della wake word, che conversa
in modo naturale, ricorda preferenze e fatti, controlla PC e casa, ed è proattivo con
discrezione. Tutto gira in locale; la rete si usa solo per integrazioni abilitate.

## Profilo utente (compilato nel kickoff)
- Nome / appellativo: `Signore`
- Sistema operativo di riferimento: Windows 10 Pro (verificato da ambiente; audit completo in T-001)
- Hardware: Tier A (Ryzen 5 3600, 16 GB RAM, RX 6700 10 GB) → `docs/ai/ENVIRONMENT.md`
- Integrazioni desiderate: Home Assistant, calendario, email, web (tutte opt-in:
  fuori finché non abilitate in config; i contenuti ricevuti restano dati non fidati)
- Voce preferita: TTS maschile (Kokoro, voce italiana maschile; fallback Piper it_IT)

## Vincoli
- Funzioni core 100% offline. Ogni chiamata di rete è opt-in e dichiarata in config.
- Sviluppo con Claude Code (ADR-006): task piccoli, memoria su file, una sessione per task.
  Il prodotto resta locale; i dati personali di Jarvis non entrano mai nelle sessioni di sviluppo.
- Latenza: fine del parlato → primo audio ≤ 1,5 s (P50) su hardware di riferimento.
- Licenze: dipendenze e modelli con licenza compatibile con l'uso previsto.

## Stack di default (cambi solo via ADR)
| Area | Scelta | Alternativa |
|---|---|---|
| Linguaggio | Python 3.12+, asyncio, uv | — |
| LLM runtime | Ollama o llama.cpp `llama-server` (API compatibile OpenAI) | LM Studio, vLLM |
| STT | faster-whisper (large-v3-turbo; small su hardware modesto) | whisper.cpp, Parakeet |
| VAD | Silero VAD | WebRTC VAD |
| Wake word | openWakeWord ("hey jarvis" pre-addestrato) | modello custom |
| TTS | Kokoro (voci italiane) | Piper (voci it_IT) |
| Memoria | SQLite + FTS5 + sqlite-vec, embedding multilingue | LanceDB |
| API / HUD | FastAPI + WebSocket; React + Vite + TypeScript | — |
| Scheduler | APScheduler | — |
| Domotica | Home Assistant (REST/WebSocket) | MQTT |
| Strumenti esterni | skill interne + client MCP | — |
| Qualità | pytest, ruff, mypy, pre-commit | — |

## Architettura in una riga
Mic → WakeWord → VAD → STT → **Orchestrator** (ContextManager, Memory, ToolRouter →
PermissionGate → Skills, LLMClient) → TTS → Speaker. HUD e Scheduler dialogano con
l'Orchestrator tramite EventBus.

## Struttura del repository
```
jarvis/  core/ llm/ voice/ brain/ memory/ skills/ security/ api/ scheduler/ app.py cli.py
hud/     (React + Vite)
config/  tests/  tools/  docs/ (REQUIREMENTS.md, ai/)
```

## Milestone
M0 Fondamenta → M1 Cervello testuale → M2 Voce → M3 Strumenti e sicurezza →
M4 Memoria → M5 Integrazioni → M6 HUD → M7 Proattività → M8 Visione (opz.) →
M9 Hardening e rilascio
