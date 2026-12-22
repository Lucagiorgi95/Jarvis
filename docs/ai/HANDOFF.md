# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #40 · Data: 2026-12-22 · Ruolo: AI · Task: T-310
Esito: ✅ completato, branch `t-310-spoken-ack` da unire a `main`

## Fatto
- Dopo 0,8 s di THINKING senza testo Jarvis dice una frase breve ("Un attimo.") già sintetizzata.
- Con strumenti: prima parola P50 1,03 s. La risposta vera resta a ~4,2 s.
- `bench.e2e_bench`: opzione `--tools`, misura "prima parola", giro più breve.

## In corso
- —

## Prossimo passo esatto
RUOLO=CORE · TASK=T-401 · storage SQLite e migrazioni (M4); oppure T-311 (endpointing adattivo).
L'utente deve ancora provare al microfono, indicare i servizi che usa e decidere su M10.
