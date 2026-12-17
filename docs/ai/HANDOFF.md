# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #26 · Data: 2026-12-17 · Ruolo: QA · Task: T-208 (benchmark e2e)
Esito: ✅ completato (budget primo audio mancato → T-209)

## Fatto
- `bench/e2e_bench.py`: motori veri + Ollama, sorgente in tempo reale (`LiveFeed`) e
  altoparlante simulato (`SimSink`); 8 turni + 3 barge-in; report `bench/results/e2e_2026-12-17.md`.
- Misure: STT 203 ms, primo token 532 ms (freddo 1,2 s), **primo audio P50 1,64 s / P95 3,2 s**,
  wake → chime 156 ms, barge-in → stop 0–16 ms.
- Bug corretti: (1) falso barge-in ~3 s dopo la wake word (openWakeWord non riceveva i frame
  durante l'ascolto → feature vecchie); (2) SpeechWorker moriva su eccezioni non JarvisError;
  (3) test: structlog resettato tra i test (`tests/conftest.py`), attese su condizione.

## Problemi aperti
- Tra AssistantMessage e PlaybackStarted lo stato torna IDLE (~1,4 s) → T-209.
- Inbox: wake word nel testo in follow-up; numeri in lettere visti a voce.

## Stato dei test
- `make check` verde: 249 passati (suite ripetuta 4 volte senza flaky).

## Prossimo passo esatto
RUOLO=VOICE · TASK=T-209 · primo passo: primo pezzo corto in `ClauseSplitter` + rilancio bench.
