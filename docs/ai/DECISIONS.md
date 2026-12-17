# DECISIONS — Architecture Decision Records
> Cerca con `rg -n "ADR-0|parola" docs/ai/DECISIONS.md` e leggi solo l'ADR che ti serve.
> Nuovo ADR: copia `docs/ai/templates/ADR.md`, numerazione progressiva, mai cancellare
> (un ADR superato diventa "Sostituito da ADR-xxx").

| ADR | Titolo | Stato |
|---|---|---|
| ADR-000 | Locale per default | Accettato |
| ADR-001 | Monolite modulare asyncio | Accettato |
| ADR-002 | Sviluppo con IA a contesto limitato | Accettato |
| ADR-003 | Stack tecnologico di default | Proposto (conferma in T-004) |
| ADR-004 | Modello LLM runtime | Da scrivere (T-005) |
| ADR-005 | Motori STT e TTS | Da scrivere (T-006) |

---
## ADR-000 — Locale per default
**Contesto.** Un assistente sempre in ascolto tratta dati molto personali.
**Decisione.** Tutte le funzioni core (wake word, STT, LLM, TTS, memoria) girano in locale.
Ogni integrazione di rete è disattivata di default, dichiara dominio e dati inviati, e si
abilita in `config/integrations.yaml`.
**Conseguenze.** Qualità limitata dall'hardware; serve un test che verifichi zero traffico
in uscita con la configurazione di default.

## ADR-001 — Monolite modulare asyncio
**Contesto.** Un solo utente, una sola macchina, latenza critica, sviluppo a sessioni brevi.
**Decisione.** Un unico processo Python asyncio con moduli separati che comunicano solo
tramite EventBus e interfacce in `jarvis/core/contracts.py`. Il server LLM resta un processo
esterno (Ollama / llama.cpp). Carichi CPU/GPU pesanti in executor.
**Alternative scartate.** Microservizi (overhead e complessità eccessivi); script unico
(non manutenibile da sessioni a contesto limitato).
**Conseguenze.** I confini dei moduli vanno difesi con lint di import (T-002).

## ADR-002 — Sviluppo con IA a contesto limitato
**Contesto.** Lo sviluppo è eseguito da un'IA locale con finestra ≤ 300k token.
**Decisione.** Memoria di progetto su file (`docs/ai/`), una chat per task, soglie di
contesto (🟡 33%, 🔴 50%), schede README per modulo, mappa del repository generata,
contratti congelati, review in sessione separata.
**Conseguenze.** Più documentazione da mantenere: la si tiene breve e la si verifica con
`tools/ctx_budget.py`.
**Aggiornamento 2026-12-17.** La finestra misurata in T-001 è di 131k token: le soglie
assolute di AGENTS.md §2 sono state ricalcolate (🟡 43k, 🔴 65k); percentuali invariate.

## ADR-003 — Stack tecnologico di default (Proposto)
**Decisione proposta.** Vedi tabella in PROJECT_BRIEF. Da confermare o correggere in T-004
alla luce di ENVIRONMENT.md (sistema operativo, GPU, RAM).
