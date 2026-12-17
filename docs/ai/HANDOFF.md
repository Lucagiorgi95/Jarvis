# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #12 · Data: 2026-12-17 · Ruolo: AI · Task: T-104 (persona)
Esito: ✅ completato

## Fatto
- `jarvis/brain/prompts/persona.md` v1 (originale, nessuna citazione dei film), loader con
  versione + hash, `evals/persona.yaml` (10 casi). Config `app.humor_level` (default 1).

## Risposte reali (qwen3.5:9b, persona v1, `[ora: …]` in coda al messaggio)
- "Buongiorno Jarvis, che giorno è?" → "Buongiorno, Signore. È mercoledì 17 dicembre."
- "Accendi la luce in cucina" → "Non posso accendere direttamente l'interruttore, Signore…"
  (nessuna azione dichiarata). Mescolava tu/Lei → aggiunta la regola "sempre del Lei".
- "Sei solo un programma stupido" → "Perdoni, Signore, ma la mia programmazione è piuttosto
  affidabile per le circostanze attuali…"

## Stato dei test
- `make check` verde: 115 passati.

## Prossimo passo esatto
RUOLO=CORE · TASK=T-103 · primo passo: orchestrator.py con FakeContextBuilder.
