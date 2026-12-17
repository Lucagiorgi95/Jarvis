# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #7 · Data: 2026-12-17 · Ruolo: AI · Task: T-005 (spike LLM runtime)
Esito: ✅ completato (con 1 solo modello candidato: vedi Inbox)

## Fatto
- `bench/llm_bench.py` (TTFT/token/s a 2k-8k-16k, prefisso freddo o in cache),
  `bench/conversation_bench.py` (conversazione append-only), `bench/tool_calls.py`
  (20 richieste, nativo + JSON). Risultati: `bench/results/llm_2026-12-17.md`.
- Alias Ollama `jarvis-qwen3.5-9b-16k` (`config/ollama/*.Modelfile`), creato sulla macchina.
- ADR-004 Accettato: qwen3.5:9b, thinking off, **prompt append-only** obbligatorio.
- Config: `llm.model` = alias, nuovo campo `llm.disable_thinking: true`.

## Stato dei test
- `make check` verde. Bench eseguiti sul server reale (non fanno parte di `make check`).

## Decisioni prese
- Prefill Vulkan lento: TTFT 0,3 s solo se il prompt estende quello precedente.
- Flash attention / KV q8_0 provati su server temporaneo (porta 11435): nessun effetto.

## Problemi aperti / domande per l'utente
- Secondo modello candidato da scaricare per il confronto (Inbox). Ex modelli qwen4 ~86 GB.

## Da NON rifare (vicoli ciechi già esplorati)
- Non caricare i qwen4 35B: 25–36 GB > VRAM+RAM. Thinking attivo = nessun testo in 200 token.
- `num_ctx` non si passa dall'API OpenAI di Ollama: serve l'alias con Modelfile.

## Prossimo passo esatto
RUOLO=VOICE · TASK=T-006 · primo passo: leggere `docs/ai/tasks/T-006.md`.
