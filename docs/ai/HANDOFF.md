# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #2 · Data: 2026-12-17 · Ruolo: DEVOPS · Task: T-001 (audit hardware)
Esito: ✅ completato

## Fatto
- Creato `docs/ai/ENVIRONMENT.md` (59 righe) con i dati reali → Tier A motivato.
- Contesto reale del modello di sviluppo: `qwen4:35b-uncensored-128k` = 131 072 token.
- STATUS (rischi hardware), BACKLOG (T-001 ✅ + 3 note in Inbox), task card aggiornati.

## In corso (checkpoint, una riga per passo completato)
- (niente in corso: sessione chiusa)

## Stato dei test
- Nessun test ancora (task di sola documentazione).

## Decisioni prese (se durature → ADR in DECISIONS.md)
- Tier A. Candidato runtime: `qwen3.5:9b` (6,6 GB, tutto in VRAM). Da confermare in T-005.

## Problemi aperti / domande per l'utente
- Il modello dev da 36 GB non entra in 10 GB di VRAM + 16 GB di RAM: valutare quello da 25 GB o un coder più piccolo.
- Mancano ripgrep e make; `python` è l'alias del Store (usare `py`/`uv run`).
- Variabili Ollama da impostare (contesto, flash attention, KV q8_0): vedi ENVIRONMENT.

## File toccati
- docs/ai/ENVIRONMENT.md (nuovo), STATUS.md, BACKLOG.md, HANDOFF.md, tasks/T-001.md

## Da NON rifare (vicoli ciechi già esplorati)
- `nvidia-smi` non esiste (GPU AMD). La VRAM corretta si legge dal registro
  (`HardwareInformation.qwMemorySize`), non da Win32_VideoController (limitato a 4 GB).

## Prossimo passo esatto
Utente: `winget install BurntSushi.ripgrep.MSVC` e `winget install ezwinports.make`.
Poi RUOLO=DEVOPS · TASK=T-002 · primo passo: leggere `docs/ai/tasks/T-002.md` e decidere
make o un task runner alternativo per `make check` su Windows (vedi Inbox).
