# HANDOFF
> Sovrascrivere a fine sessione (max 60 righe). La sezione "In corso" si aggiorna
> DURANTE la sessione: se la chat si interrompe, la prossima riparte da qui.

Sessione: #32 · Data: 2026-12-17 · Ruolo: CORE · Task: T-301 (Skill registry)
Esito: ✅ completato

## Fatto
- Config `skills.enabled` (default vuoto). `jarvis/skills/registry.py`: discovery con pkgutil
  dei moduli `jarvis/skills/builtin/<nome>.py` (`create(cfg) -> Skill`), nomi unici, schema
  validato all'avvio; `tools()` in ordine stabile (ADR-004).
- `jarvis/skills/schema.py`: sottoinsieme di JSON Schema senza dipendenze; `args_errors`
  produce messaggi in italiano per il modello (pronto per T-302).
- Skill d'esempio `ping` (L0), non attiva di default.

## Stato dei test
- `make check` verde: 335 passati.

## Prossimo passo esatto
RUOLO=AI · TASK=T-302 · primo passo: ciclo strumenti nell'Orchestrator con FakeLLM (ToolCall).
