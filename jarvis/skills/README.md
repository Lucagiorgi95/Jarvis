# jarvis.skills
> Scheda modulo: ≤ 50 righe. Le altre sessioni leggono QUESTA invece del codice.

**Scopo.** Strumenti di Jarvis (skill interne e client MCP) esposti al modello come ToolSpec.
**Stato.** in sviluppo — ultimo task: T-302

## API pubblica
```python
# registry.py — discovery dei moduli in builtin/, validazione all'avvio (FR-TOOL-001/002)
load_registry(cfg) -> SkillRegistry        # skills.enabled; nome sconosciuto → ConfigError
SkillRegistry(skills).tools() -> list[ToolSpec]   # ordine stabile (cache KV, ADR-004)
SkillRegistry.get(tool) -> (Skill, ToolSpec) | None · len(registry) · available() -> nomi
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
`create(cfg) -> Skill`; poi `skills.enabled: [<nome>]`. Nomi degli strumenti unici, livello
L0–L3 e `timeout_s` nel ToolSpec; la descrizione contiene le parole d'uso ("timer",
"avviso"…): il router sceglie per pertinenza lessicale (ADR-009). Test con fake dei servizi esterni (FR-TOOL-008).
Esempio: `builtin/ping.py` (L0, non attiva di default).

## Eventi
- Consuma: —
- Produce: —

## Dipendenze
- interne: `jarvis.core`
- esterne: —

## Limiti noti / TODO
- Senza Permission Gate (fino a T-303) solo L0–L1. Skill base: T-304. MCP: M5.
- Pertinenza lessicale: sinonimi assenti dalla descrizione non attivano lo strumento.
