# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #10 · Data: 2026-12-17 · Ruolo: CORE · Task: T-101 (LLMClient)
Esito: ✅ completato

## Fatto
- `jarvis/llm/openai_compat.py`: OpenAICompatClient (SSE, tool call ricomposte, timeout
  connessione/primo token/totale, retry solo prima dello stream, cancellazione pulita).
- `jarvis/llm/smoke.py` + test `llm` sul server reale. Config: `llm.first_token_timeout_s` (30 s,
  un prompt freddo da 6k token impiega ~17 s), `connect_timeout_s` 2 s.
- 10 test con httpx.MockTransport (tool call in 4 chunk, 500→retry, 404 no retry, cancel).

## Stato dei test
- `make check` verde: 102 passati; `pytest -m llm` verde sul server reale.

## Prossimo passo esatto
RUOLO=CORE · TASK=T-102 · primo passo: bozza in scratchpad (bus.py, test_bus.py) da rivedere.
