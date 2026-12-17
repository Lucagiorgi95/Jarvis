# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #36 · Data: 2026-12-17 · Ruolo: AI · Task: T-307 (latenza dei turni)
Esito: ✅ completato

## Fatto
- `bench/turn_latency.py` (10 turni, `--tools`, `--out`); report
  `bench/results/turn_latency_2026-12-17.md`.
- Causa: col modello ibrido la cache vale solo per prompt che *estendono* il precedente; il
  blocco strumenti variabile e la finestra di decisione scorrevole la invalidavano.
- ToolLoop: la risposta parlata non riceve mai strumenti; il passo snello decide tutte le
  chiamate in ciclo (catene comprese) fino al primo "NO"; finestra ancorata all'inizio turno.
- `clock` non più attiva di default (data/ora sono già nel bracket di ogni messaggio).
- ADR-009 aggiornato. Risultato: TTFT 10° turno 485 ms; turni con strumenti 2,3–3,4 s.

## Problemi aperti
- Turni con strumenti ancora > 2 s (Inbox → M9). HUD: proposta di anticipare M6, in attesa.

## Stato dei test
- `make check` verde: 430 passati.

## Prossimo passo esatto
RUOLO=INTEGRATIONS · TASK=T-304b · primo passo: `jarvis/skills/builtin/reminder.py` sul modello
di `timer.py`, poi `system_info.py` con psutil (motivazione nella card).
