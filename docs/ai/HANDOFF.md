# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #37 · Data: 2026-12-17 · Ruolo: INTEGRATIONS · Task: T-304b (promemoria, info sistema)
Esito: 🟡 codice e test completi; manca la prova reale col 9B

## Fatto
- `reminder` (L1 add/cancel, L0 list): "HH:MM" oggi o domani, oppure tra N minuti; senza testo
  = sveglia; avviso SpeakRequest. In memoria fino a M4.
- `system_info` (L0): CPU, RAM, disco, batteria (desktop: "nessuna batteria"). Dipendenza
  `psutil` 7.2.2 (BSD-3; alternativa ctypes scartata), mypy: in ignore_missing_imports.
- Attive di default: calc, timer, reminder, system_info.
- Report T-307 corretto: i picchi erano quasi certamente un altro modello Ollama in VRAM.

## Problemi aperti
- In VRAM c'è un modello Ollama dell'utente (HauhauCS Qwen3.5 9B Q6_K, "Forever"): con 10 GB i
  due modelli si scambiano → misure e prove reali falsate. Prove reali sospese fino a risposta.
- Domande aperte all'utente: anticipare l'HUD (M6) dopo M3? Usa quell'altro modello in parallelo?

## Stato dei test
- `make check` verde: 447 passati.

## Prossimo passo esatto
RUOLO=SECURITY · TASK=T-305 · primo passo: marcatura `untrusted` nei ToolResult e delimitazione
dei contenuti non fidati nel contesto; poi prova reale T-304b con la GPU libera.
