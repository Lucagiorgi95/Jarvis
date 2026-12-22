# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #44 · Data: 2026-12-22 · Ruolo: INTEGRATIONS · Task: T-503a
Esito: 🟡 skill pronta su branch `t-503-web-search`; manca il motore di ricerca (T-503b)

## Fatto
- `web_search` opt-in con interfaccia SearXNG, provata con un server finto. Dettagli in `tasks/T-503a.md`.

## In corso
- T-503b: `ddgs` scartato (2 domande su 5). Serve la scelta dell'utente: API con chiave o SearXNG in Docker.

## Prossimo passo esatto
RUOLO=INTEGRATIONS · TASK=T-503b · con il motore scelto: ADR-014 e, se è un'API, adattatore
dietro `WebSkill` con chiave in `.env`.
