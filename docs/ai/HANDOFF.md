# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #34 · Data: 2026-12-17 · Ruolo: SECURITY · Task: T-303 (Permission Gate)
Esito: ✅ completato

## Fatto
- `jarvis/security/gate.py`: PolicyGate (L0/L1 allow, L2 confirm, L3 deny salvo l3_enabled+PIN;
  untrusted L1→L2), `verify_pin` a tempo costante.
- `jarvis/security/audit.py`: SQLite append-only (trigger), alimentato da `ToolCallCompleted` +
  decisioni del Gate; file creato al primo uso; segreti oscurati negli argomenti.
- `jarvis/core/confirm.py`: ConfirmationDesk posseduta dall'Orchestrator; ConfirmationRequired +
  SpeakRequest, AWAITING_CONFIRMATION, risposta via `submit` ("sì"/"no", PIN per L3), timeout.
- CLI chat e vista live mostrano la domanda (🔐). ToolRouter.use_confirmer.
- Prova reale (9B): "Manda un messaggio a Marco" → "Procedo? … Risponda sì o no." → sì esegue,
  no annulla; due righe in audit.

## Problemi aperti
- Orchestrator a 312 righe (Inbox → M9). L'utente chiede quando avrà l'HUD (M6): proposta di
  anticiparlo dopo M3, in attesa di risposta.

## Stato dei test
- `make check` verde: 395 passati.

## Prossimo passo esatto
RUOLO=AI · TASK=T-304 · primo passo: `jarvis/skills/builtin/clock.py` (data/ora, L0) + timer (L1).
