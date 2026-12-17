# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #14 · Data: 2026-12-17 · Ruolo: AI · Task: T-105 (ContextManager)
Esito: ✅ completato

## Fatto
- `jarvis/brain/context_manager.py` (+ `context_utils.py`, `prompts/summarizer.md` v1):
  prompt append-only, `[ora: …]` in coda al messaggio utente, riassunto in background
  oltre l'80% del budget e poi riscaldamento della cache, troncamento inizio+fine.
- 9 test: 200 turni entro budget, prefisso identico tra turni, riassunto usato al turno
  successivo, riassunto fallito che libera comunque il budget, turno annullato non salvato.

## Prova reale (5 turni, persona v1)
- TTFT 1031 → 453 → 360 → 422 → 375 ms: il riuso della cache funziona.
- Qualità da misurare (Inbox): mese sbagliato nella data a parole, orario dimenticato.

## Stato dei test
- `make check` verde: 130 passati.

## Prossimo passo esatto
RUOLO=CORE · TASK=T-106 · primo passo: `jarvis chat` che collega LLM, ContextManager,
Orchestrator e bus nel composition root `jarvis/app.py`.
