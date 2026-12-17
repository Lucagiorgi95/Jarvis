# jarvis (pacchetto)
> Scheda del pacchetto radice. Dettagli nelle schede dei singoli moduli.

**Scopo.** Monolite modulare asyncio (ADR-001): ogni sottopacchetto è un modulo che dipende
solo da `jarvis.core`; `app.py` (composition root) e `cli.py` collegano tutto.
`app.py`: `build_app(cfg, fake_llm=False) -> JarvisApp` (bus, llm, context, orchestrator).
`chat.py`: REPL di `jarvis chat` su `asyncio.Runner` (Ctrl+C annulla il turno, non esce).
`app_doctor.py`: controlli di `jarvis doctor` (funzioni `async (cfg) -> CheckResult`).

## Moduli
| Modulo | Scopo |
|---|---|
| `core` | contratti, eventi, errori, config, logging, EventBus, Orchestrator |
| `llm` | client del server LLM locale |
| `brain` | persona, prompt, ContextManager |
| `voice` | wake word, VAD, STT, TTS, audio |
| `memory` | memoria a lungo termine |
| `skills` | strumenti (skill interne, MCP) |
| `security` | Permission Gate, audit, contenuti non fidati |
| `api` | API locale per l'HUD |
| `scheduler` | promemoria e proattività |

## Confini (verificati da `make imports`)
- tutti → `jarvis.core`; nessun import tra moduli pari; solo `app`/`cli` importano tutto.
