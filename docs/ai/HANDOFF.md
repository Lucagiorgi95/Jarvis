# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #39 · Data: 2026-12-20 · Ruoli: CORE, FRONTEND · Task: T-601, T-602, T-603, T-605
Esito: ✅ HUD utilizzabile (`uv run jarvis hud --voice`)

## Fatto
- API locale + WebSocket (`jarvis/api`, ADR-012) e composizione `jarvis/hud_app.py`.
- HUD React in `hud/`: nucleo animato, conversazione, attività, conferme, sistema, modalità privata.
- Provato col modello reale: chat, conferma L2 col pulsante, reload, riconnessione, voce.
- Corretti: ascolto non interrotto da Esc/testo (annullava il turno dopo); log delle librerie a DEBUG.

## In corso
- —

## Prossimo passo esatto
RUOLO=AI · TASK=T-310 · latenza dei turni con strumenti; oppure T-604 (impostazioni) o M4 (memoria).
L'utente deve ancora indicare i servizi che usa (Home Assistant, calendario, email) e decidere su M10.
