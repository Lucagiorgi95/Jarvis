# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #44 · Data: 2026-12-22 · Ruolo: INTEGRATIONS · Task: T-503a
Esito: 🟡 skill pronta su branch `t-503-web-search`; manca il motore di ricerca (T-503b)

## Fatto
- `web_search` opt-in con interfaccia SearXNG, provata con un server finto. Dettagli in `tasks/T-503a.md`.

## In corso
- T-503b: provare `ddgs` 9.16.1 in un ambiente isolato (funziona? quanto è veloce? blocchi?).

## Prossimo passo esatto
RUOLO=INTEGRATIONS · TASK=T-503b · se `ddgs` regge: ADR-014 (motore), adattatore dietro `WebSkill`.
Altrimenti: SearXNG su un altro dispositivo di casa, oppure un'API di ricerca con chiave.
