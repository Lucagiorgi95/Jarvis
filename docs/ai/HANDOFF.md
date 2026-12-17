# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #16 · Data: 2026-12-17 · Ruolo: QA · Task: T-107 (valutazione v0)
Esito: ✅ completato

## Fatto
- `evals/run.py --suite m1 [--model M] [--judge] [--fake]`: stessa pipeline di produzione,
  tabella per categoria (≤ 20 righe), JSON in `evals/results/`.
- `evals/checks.py`: max_sentences, contains, forbid, any_of + no_markdown e language_it
  sempre attivi. 30 casi in `evals/m1/` (persona 10, brevità 5, onestà 5, parlato 5, memoria 5).

## Baseline (qwen3.5:9b, temp 0.6, 2 esecuzioni)
- 26/30 → 27/30 (variazione ±1 tra esecuzioni). Giudice LLM medio ~3.9/5 (indicatore debole).
- Errore sistematico: numeri a parole ("cinquisei", "Sessant'è"). Decisione in Inbox per T-108.
- Altri errori osservati: stato inventato ("le luci sono ancora accese"), un caso di memoria
  multi-turno, saluto prolisso.

## Stato dei test
- `make check` verde: 151 passati.

## Prossimo passo esatto
RUOLO=ARCHITECT · TASK=T-108 · primo passo: leggere `docs/ai/tasks/T-108.md`, review di M1.
