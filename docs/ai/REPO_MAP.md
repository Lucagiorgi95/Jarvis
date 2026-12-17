# REPO MAP
> Generato da `tools/repo_map.py` il 2026-12-17 13:35 (dettaglio 2). Non modificare a mano.
> Formato: `file` (righe) — docstring; sotto, simboli pubblici.

## jarvis/
- `jarvis/__init__.py` (4) — J.A.R.V.I.S. Local: assistente personale vocale in italiano, 100% locale.
- `jarvis/app.py` (4) — Composition root: costruisce e collega i moduli. Unico punto che importa tutto.
- `jarvis/cli.py` (26) — Riga di comando `jarvis`.
  - version() -> None
  - main() -> None

## jarvis/api/
- `jarvis/api/__init__.py` (2) — jarvis.api: API locale FastAPI + WebSocket per l'HUD.

## jarvis/brain/
- `jarvis/brain/__init__.py` (2) — jarvis.brain: Persona, prompt versionati e ContextManager.

## jarvis/core/
- `jarvis/core/__init__.py` (2) — jarvis.core: Contratti, eventi, errori, config, logging, EventBus e Orchestrator.

## jarvis/llm/
- `jarvis/llm/__init__.py` (2) — jarvis.llm: client verso il server LLM locale (API compatibile OpenAI).

## jarvis/memory/
- `jarvis/memory/__init__.py` (2) — jarvis.memory: Memoria a lungo termine.

## jarvis/scheduler/
- `jarvis/scheduler/__init__.py` (2) — jarvis.scheduler: Promemoria, routine e proattività (APScheduler).

## jarvis/security/
- `jarvis/security/__init__.py` (2) — jarvis.security: Permission Gate L0-L3, conferme, audit log, contenuti non fidati.

## jarvis/skills/
- `jarvis/skills/__init__.py` (2) — jarvis.skills: strumenti di Jarvis (skill interne e client MCP).

## jarvis/voice/
- `jarvis/voice/__init__.py` (2) — jarvis.voice: Pipeline vocale.

