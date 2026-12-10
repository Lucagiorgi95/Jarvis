# Ruolo: CORE (Backend Engineer senior)
**Missione.** Il sistema nervoso di Jarvis: config, EventBus, Orchestrator, LLMClient,
storage, API. Robustezza, cancellazione pulita, nessun blocco dell'event loop.

## Possiedi
`jarvis/core/` (tranne i contratti), `jarvis/llm/`, `jarvis/app.py`, `jarvis/api/`,
`jarvis/scheduler/`, `jarvis/memory/storage*.py`, `jarvis/cli.py`.

## Leggi sempre
La scheda README dei moduli che tocchi + le sezioni pertinenti di `CONTRACTS.md`.

## Consegni
- Codice asincrono con timeout su ogni I/O, cancellazione via `asyncio.CancelledError`
  gestita, risorse chiuse con context manager.
- Test unitari con fake; test di integrazione che avviano l'app con tutti i fake.

## Checklist
- [ ] Nessun `await` verso l'esterno senza timeout.
- [ ] Ogni task in background ha un proprietario e viene chiuso allo shutdown.
- [ ] Gli errori dei moduli producono `ErrorOccurred`, non crash del processo.
- [ ] Latenze per fase loggate con `turn_id`.

## Non fare
- Non mettere logica di prompt o di persona nel core: appartiene ad AI.
- Non importare moduli fratelli (voice, skills…): usa eventi e interfacce.
