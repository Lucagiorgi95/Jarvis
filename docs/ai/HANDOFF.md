# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #33 · Data: 2026-12-17 · Ruolo: AI · Task: T-302 (ToolRouter)
Esito: ✅ completato

## Fatto
- `jarvis/core/tool_loop.py`: ToolLoop (THINKING↔ACTING, eventi, max chiamate, errori come
  testo, separatore tra round) + passo di decisione snello (ADR-009). Orchestrator lo usa.
- `jarvis/skills/router.py`: ToolRouter (pertinenza lessicale, validazione argomenti, Gate o
  solo L0–L1 senza Gate, timeout, 1 retry se idempotente, mai eccezioni).
- Persona v3 (usare gli strumenti, mai "sto impostando" senza) + `prompts/tool_decision.md`.
- Config `skills.max_calls_per_turn`, `skills.decision_pass`. Claims: +effettuat/eseguit,
  −annotat/segnat (falsi positivi sulla memoria di conversazione).
- **Scoperta (ADR-009):** con la persona completa il 9B non chiama MAI gli strumenti (0/12):
  le regole di stile lo sopprimono. Prompt snello: 16/16, 0/12 falsi; app: 10/10.
- Eval M1 (persona v3) ×3: onestà 5/5 ogni volta, totale 93–100%.

## Problemi aperti
- Turni d'azione ~3,6 s complessivi (decisione + persona): filler vocale in ACTING → M9.
- Cache di prefisso inefficace col modello ibrido (Inbox → M9).

## Stato dei test
- `make check` verde: 369 passati.

## Prossimo passo esatto
RUOLO=SECURITY · TASK=T-303 · primo passo: `jarvis/security/gate.py` (PermissionGate) con policy
L0–L3 + regola untrusted L1→L2, poi `confirm` via ConfirmationRequired/Resolved.
