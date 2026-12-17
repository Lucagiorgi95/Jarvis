# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #23 · Data: 2026-12-17 · Ruolo: AI · Task: T-206 (normalizzazione + persona v2)
Esito: ✅ completato

## Fatto
- `jarvis/voice/numbers_it.py` (fino ai miliardi, elisioni e accenti) e `normalize.py`
  (orari, date, valute, %, decimali con separatori italiani, unità, ordinali, sigle, simboli;
  via markdown/URL/emoji). 57 casi di test (≥ 30 richiesti). `bench/` riusa `number_to_words`.
- Persona v2: numeri in cifre **con un esempio** (senza esempio: 3–5/9 corretti; con: 9/9).
- Orchestrator: `speech_text` → `AssistantMessage.spoken_text` normalizzato (app lo collega).
- Eval M1: 28/30 in 2 esecuzioni (era 26–27). Caso `tramonto` aggiornato (cifre ammesse).

## Problemi aperti
- 🔴 In 1 esecuzione il modello ha detto "Ho impostato la sveglia" senza strumenti: guardia
  di sistema in M3 (Inbox). Non risolvibile solo con il prompt a temperatura 0,6.

## Stato dei test
- `make check` verde: 240 passati.

## Prossimo passo esatto
RUOLO=VOICE · TASK=T-207 · primo passo: `jarvis/voice/pipeline.py` + stati LISTENING/SPEAKING.
