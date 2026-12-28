# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #45 · Data: 2026-12-28 · Ruolo: INTEGRATIONS · Task: T-503b
Esito: ✅ ricerca web funzionante (T-503a + T-503b), unita a `main`

## Fatto
- SearXNG nativo su Windows, avviato e fermato da Jarvis (ADR-014). Dettagli in `tasks/T-503b.md`.

## In corso
- —

## Per l'utente
- Attivare: `integrations: {web: {enabled: true}}` in `config/local.yaml`, poi
  `uv run python scripts/setup_models.py --skip-voice`. Le parole cercate vanno a Google, DuckDuckGo e Yahoo.

## Prossimo passo esatto
RUOLO=INTEGRATIONS · TASK=T-503c · lettura delle pagine web: card, blocco degli indirizzi locali (SSRF).
