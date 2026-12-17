# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #35 · Data: 2026-12-17 · Ruolo: INTEGRATIONS · Task: T-304a (skill di base)
Esito: ✅ completato (T-304 spezzato: T-304b promemoria + system_info)

## Fatto
- Skill attive di default: `clock` (L0), `calc` (L0, AST sicuro: percentuali, "per", radice),
  `timer` (L1 start/cancel, L0 list; scadenza → SpeakRequest "Signore, il timer … è scaduto").
- Registry: `SkillDeps(bus, now)`, factory `create(cfg, deps)`, `aclose()` (chiamato da app).
- Router: parole da 3 lettere ("ora", "ore") + stopword italiane.
- CLI chat e vista live mostrano gli avvisi 🔔 (SpeakRequest), senza ripetere la conferma 🔐.
- Prova reale (9B): ora/data, 1234×56, 15% di 80, timer 5 s con avviso, elenco timer: tutto ok.
- Copertura `jarvis/skills` 95%.

## Problemi aperti
- **Latenza:** saluto al 7° turno 5 s, turni con strumenti 3,3–7,3 s → T-307 (prossimo).
- HUD: l'utente chiede quando arriva; proposta di anticipare M6 dopo M3 (in attesa).

## Stato dei test
- `make check` verde: 427 passati.

## Prossimo passo esatto
RUOLO=AI · TASK=T-307 · primo passo: `bench/turn_latency.py` (10 turni, TTFT per turno).
