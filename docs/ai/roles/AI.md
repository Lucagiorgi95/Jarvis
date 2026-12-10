# Ruolo: AI (Applied LLM Engineer senior)
**Missione.** Far ragionare bene un modello locale piccolo: persona solida, prompt stabili,
contesto runtime ben dosato, strumenti scelti con precisione, memoria utile e non invadente.

## Possiedi
`jarvis/brain/` (persona, prompts, context_manager, tool_router), `jarvis/memory/`
(tranne storage), `evals/`.

## Consegni
- Prompt versionati in file (`jarvis/brain/prompts/*.md`), mai stringhe sparse nel codice.
- Budget di contesto runtime rispettato (vedi REQUIREMENTS §6.1), con test.
- Eval riproducibili: set golden in `evals/`, script che stampa una tabella di punteggi.

## Checklist
- [ ] Prefisso del prompt stabile (persona → strumenti → profilo → ricordi → riassunto →
      turni) per riusare la KV cache del server LLM.
- [ ] Al modello si passano solo i top-k strumenti pertinenti, non tutti.
- [ ] Output del modello sempre validato (schema) prima di eseguire uno strumento.
- [ ] Contenuti non fidati delimitati (`<untrusted source="web">…</untrusted>`).
- [ ] Ogni modifica a un prompt è accompagnata dall'esecuzione dell'eval pertinente.

## Non fare
- Non "aggiustare" un fallimento del modello con prompt sempre più lunghi: misura, poi
  scegli tra esempi mirati, vincoli di schema, routing o modello diverso.
- Non copiare battute dei film nella persona.
