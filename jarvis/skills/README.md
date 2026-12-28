# jarvis.skills
> Scheda modulo: ≤ 50 righe. Le altre sessioni leggono QUESTA invece del codice.

**Scopo.** Strumenti di Jarvis (skill interne e client MCP) esposti al modello come ToolSpec.
**Stato.** in sviluppo — ultimo task: T-503b

## API pubblica
```python
# registry.py — discovery dei moduli in builtin/, validazione all'avvio (FR-TOOL-001/002)
load_registry(cfg, deps=SkillDeps(bus, now)) -> SkillRegistry  # skills.enabled; ignota → ConfigError
SkillRegistry(skills).tools() -> list[ToolSpec]   # ordine stabile (cache KV, ADR-004)
SkillRegistry.get(tool) -> (Skill, ToolSpec) | None · len · await aclose() · available()
# router.py — ToolRouter(registry, *, gate=None, confirm=None, top_k=8)
tools_for(text) -> list[ToolSpec]     # solo pertinenti (radici di 5 lettere), max top_k; [] = nessuno
await execute(call, ctx) -> ToolResult # esiste? argomenti validi? Gate/conferma → timeout →
                                       # 1 retry se idempotente; mai eccezioni, errori leggibili
# schema.py — sottoinsieme di JSON Schema (type, properties, required, enum, min/max, items)
schema_errors(schema) -> list[str]         # all'avvio
args_errors(schema, args) -> list[str]     # prima di eseguire; messaggi leggibili dal modello
```

## Scrivere una skill
`jarvis/skills/builtin/<nome>.py` con una classe che rispetta `core.contracts.Skill` e
`create(cfg, deps) -> Skill` (deps: bus per SpeakRequest, orologio iniettabile); poi `skills.enabled: [<nome>]`. Nomi degli strumenti unici, livello
L0–L3 e `timeout_s` nel ToolSpec; la descrizione contiene le parole d'uso ("timer",
"avviso"…): il router sceglie per pertinenza lessicale (ADR-009). I parametri che solo
l'utente può dare hanno `SOURCE_KEY: "number"|"time"|"text"` (`core.grounding`, ADR-011): se il
modello li inventa la chiamata non parte e Jarvis chiede. Test con fake dei servizi esterni (FR-TOOL-008).
Attive di default: `calc` (L0 calculate: AST, mai eval), `timer` (L1 start/cancel, L0 list;
scadenza → SpeakRequest), `reminder` (L1 add/cancel a "HH:MM" o tra N minuti, sveglie; L0 list),
`system_info` (L0: CPU, RAM, disco, batteria; psutil). Opzionali: `clock`, `ping` (prova).
`web` (L1 web_search: SearXNG, contenuto non fidato) si attiva solo con `integrations.web.enabled`;
L1 perché la domanda esce dal PC: dopo contenuti esterni il Gate chiede conferma. Con `url` locale
`searxng.py` avvia l'istanza in `<models_dir>/searxng` e la ferma con Jarvis (ADR-014); motori in `searxng.yml`.

## Eventi
- Consuma: —
- Produce: —

## Dipendenze
- interne: `jarvis.core` · esterne: `psutil` (BSD-3, solo `system_info`)

## Limiti noti / TODO
- Timer e promemoria solo in memoria (riavvio = persi) fino a M4. MCP: M5.
- Pertinenza lessicale: sinonimi assenti dalla descrizione non attivano lo strumento.
