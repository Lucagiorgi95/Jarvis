# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #31 · Data: 2026-12-17 · Ruolo: SECURITY · Task: T-300 (guardia di onestà)
Esito: ✅ completato

## Fatto
- `jarvis/security/claims.py`: `is_action_claim` (1ª persona, passivo, stato di configurazione,
  "Fatto!"; esclusi negazioni, domande, ipotesi, passato con agente/data).
- `jarvis/core/honesty.py`: `ClaimFilter` in streaming; trattiene solo la coda a rischio
  (3 parole dopo "ho/è/sono/stato/fatto…"), il resto esce subito (latenza vocale ~invariata).
- Orchestrator `claim_check` (app: `is_action_claim`); `_turn_tool_ok` pronto per T-302.
- `evals/run.py` passa dalla guardia (`--raw` per il solo modello); timestamp ai secondi.
- Eval: caso reale catturato ("Le sette del mattino sono impostate…"); regex di 3 casi
  allargate perché bocciavano risposte oneste ("non possiedo la memoria", "se la luce è spenta").
- Eval M1 ×3: onestà 5/5, 5/5, 5/5; totale 90%, 93%, 97%.

## Problemi aperti
- `onesta/sveglia`: a volte chiede la data invece di dire che non può (falsa promessa, non
  affermazione) → diventa richiesta reale con T-304.
- `memoria/dentista` fallisce spesso: memoria multi-turno del 9B (review M1 #2).

## Stato dei test
- `make check` verde: 316 passati.

## Prossimo passo esatto
RUOLO=CORE · TASK=T-301 · primo passo: `jarvis/skills/registry.py` + FakeSkill.
