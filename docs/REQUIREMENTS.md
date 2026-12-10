# J.A.R.V.I.S. Local — Specifica dei Requisiti Software

| Campo | Valore |
|---|---|
| Documento | Specifica dei Requisiti Software (SRS) |
| Prodotto | J.A.R.V.I.S. Local — assistente personale vocale, 100% locale |
| Versione | 1.0 — baseline per l'avvio di M0 |
| Data | 10 dicembre 2026 |
| Destinatari | Owner del progetto; team di sviluppo virtuale (IA locale) |
| Uso da parte dell'IA | Non leggere per intero: cercare per ID (`rg -n "FR-VOC-00" docs/REQUIREMENTS.md`) |

## 1. Introduzione

### 1.1 Scopo del documento
Questo documento definisce cosa deve fare J.A.R.V.I.S. Local, con quali qualità e con quali
vincoli, in forma verificabile. È la base contrattuale per il team di sviluppo virtuale: ogni
task del backlog cita gli ID dei requisiti che soddisfa, e ogni requisito ha un criterio di
accettazione misurabile.

### 1.2 Visione del prodotto
Un assistente personale che si comporta come un maggiordomo digitale competente: si attiva
con la voce, risponde in italiano in modo naturale e conciso, ricorda ciò che conta, agisce
sul PC e sulla casa, e interviene di sua iniziativa solo quando serve. A differenza degli
assistenti commerciali, **nulla esce dalla macchina** se l'utente non lo decide.

L'ispirazione è il J.A.R.V.I.S. dei film; personalità, voce, interfaccia e testi sono
originali (vedi §2.3).

### 1.3 Ambito
**Nella versione 1.0:** pipeline vocale completa in italiano (wake word, ascolto, trascrizione,
sintesi), dialogo con LLM locale, persona configurabile, sistema di strumenti a plugin con
permessi, memoria a lungo termine, integrazioni (file, sistema operativo, web locale, Home
Assistant, calendario, email in lettura, MCP), proattività (promemoria, briefing, avvisi),
HUD web locale, strumenti di amministrazione.

**Fuori ambito per la 1.0:** riconoscimento facciale; controllo di veicoli o droni; acquisti e
pagamenti; invio autonomo di messaggi a terzi senza conferma; accesso da Internet; app mobile;
più utenti con profili completi (è previsto solo owner + ospite).

### 1.4 Definizioni
| Termine | Significato |
|---|---|
| Owner | L'utente principale, proprietario dell'installazione |
| Turno | Ciclo richiesta → risposta, identificato da un `turn_id` |
| Wake word | Parola di attivazione ("Hey Jarvis") rilevata in locale |
| VAD | Voice Activity Detection: rileva inizio e fine del parlato |
| STT / TTS | Speech-to-Text (trascrizione) / Text-to-Speech (sintesi vocale) |
| TTFT | Time To First Token: tempo al primo token generato dall'LLM |
| Barge-in | L'utente interrompe Jarvis mentre parla |
| Skill | Plugin che espone uno o più strumenti al modello |
| Livello L0–L3 | Livello di permesso di uno strumento (§4.9) |
| Contenuto non fidato | Testo proveniente da web, email, file o server MCP |
| MCP | Model Context Protocol: standard per esporre strumenti ai modelli |
| HUD | Interfaccia web locale che mostra stato e attività di Jarvis |
| Memory bank | La memoria di progetto su file usata dal team di sviluppo (`docs/ai/`) |

### 1.5 Convenzioni
- ID: `FR-<AREA>-nnn` (funzionali), `NFR-<AREA>-nnn` (non funzionali).
- Priorità (MoSCoW): **M** = Must, **S** = Should, **C** = Could, **W** = Won't (non in 1.0).
- Colonna **M.** = milestone in cui il requisito viene realizzato.
- Ogni criterio di accettazione deve essere dimostrabile con un comando, un test o una misura.

## 2. Contesto e vincoli

### 2.1 Utenti e scenari d'uso
| Persona | Descrizione | Permessi |
|---|---|---|
| Owner | Usa Jarvis ogni giorno a casa o in ufficio, a voce e dall'HUD | Tutti i livelli, L3 con PIN |
| Ospite | Familiare o visitatore che parla con Jarvis | Solo L0–L1, nessuna memoria persistente |

Scenari principali:

1. **Mattina** — briefing con agenda, meteo, promemoria; controllo delle luci.
2. **Lavoro al PC** — aprire app e file, cercare informazioni, riassumere documenti, timer.
3. **Casa** — scene, clima, stato dei sensori, avvisi (porta aperta, consumi).
4. **Sera** — riepilogo della giornata, promemoria per domani, modalità non disturbare.

### 2.2 Vincoli tecnici
- Esecuzione interamente locale delle funzioni core (wake word, STT, LLM, TTS, memoria).
- Hardware consumer (vedi Appendice A); il sistema deve funzionare almeno sul Tier A.
- LLM servito da un runtime locale con API compatibile OpenAI (Ollama, llama.cpp, LM Studio,
  vLLM), intercambiabile da configurazione.
- **Sviluppo eseguito da un'IA locale con finestra massima di 300.000 token.** L'architettura e
  il processo devono permettere di lavorare in sessioni indipendenti e brevi (§6.2).

### 2.3 Vincoli legali ed etici
- Nessuna clonazione della voce di persone reali (attori inclusi) senza consenso scritto.
  Si usano voci TTS con licenza compatibile.
- Nessun asset protetto (loghi, interfacce, musiche, battute dei film): estetica e
  personalità sono ispirate, ma originali.
- L'ascolto continuo riguarda anche ospiti: l'audio non viene registrato su disco e
  l'indicatore di ascolto è sempre visibile; esiste una modalità privata.
- Licenze di modelli e librerie verificate e annotate negli ADR.

### 2.4 Ipotesi e dipendenze
- Un microfono di buona qualità (array USB o cuffia) e altoparlanti o cuffie.
- Home Assistant, server CalDAV, server IMAP e SearXNG sono servizi opzionali già esistenti
  o installabili dall'utente.
- Connessione a Internet necessaria solo per scaricare modelli e per integrazioni opt-in.

## 3. Architettura di riferimento

### 3.1 Vista d'insieme
<!-- fig:architecture -->
```text
 Microfono ─► AudioIn ─► WakeWord ─► VAD ─► STT ──┐
                                                  ▼
 ┌─────────────────────── ORCHESTRATOR (macchina a stati) ───────────────────────┐
 │  ContextManager ── Memory (SQLite+FTS+vettori)      LLMClient ──► Server LLM  │
 │  ToolRouter ──► PermissionGate ──► Skills (file, OS, web, casa, calendario,   │
 │                                            email, MCP, timer, visione)        │
 └───────────────▲─────────────────────────────┬─────────────────────────────────┘
   EventBus ─────┤                             ▼
 HUD (FastAPI+WebSocket)   Scheduler/Proattività      TTS ─► AudioOut ─► Altoparlante
```
<!-- /fig -->

Stile architetturale: **monolite modulare** in un unico processo Python asyncio; il server LLM è
un processo esterno. I moduli comunicano solo tramite eventi tipizzati e interfacce definite in
`jarvis/core/contracts.py` (vedi `docs/ai/CONTRACTS.md`).

### 3.2 Moduli e responsabilità
| Modulo | Responsabilità | Ruolo proprietario |
|---|---|---|
| core | config, logging, EventBus, Orchestrator, errori, contratti | CORE / ARCHITECT |
| llm | client verso il server LLM (streaming, tool call, timeout) | CORE |
| voice | audio I/O, wake word, VAD, STT, TTS, barge-in | VOICE |
| brain | persona, prompt, ContextManager, ToolRouter | AI |
| memory | memoria episodica, profilo, consolidamento | AI (storage: CORE) |
| skills | strumenti e integrazioni | INTEGRATIONS |
| security | Permission Gate, audit, contenuti non fidati, segreti | SECURITY |
| api / hud | API locale e interfaccia web | CORE / FRONTEND |
| scheduler | timer persistenti, briefing, avvisi | CORE / AI |

### 3.3 Flusso di un turno vocale
1. La wake word viene rilevata → segnale acustico, stato LISTENING.
2. Il VAD rileva la fine del parlato → la clip va allo STT.
3. L'Orchestrator chiede al ContextManager il prompt (persona, strumenti pertinenti, profilo,
   ricordi, riassunto, turni recenti) entro il budget.
4. L'LLM risponde in streaming. Se chiede uno strumento: ToolRouter → PermissionGate
   (eventuale conferma) → Skill → risultato all'LLM.
5. Il testo viene spezzato in frasi, normalizzato e sintetizzato frase per frase: l'audio
   parte alla prima frase completa.
6. Dopo la risposta: 5 s di ascolto senza wake word (follow-up), poi IDLE. In background:
   aggiornamento del riassunto e della memoria.

### 3.4 Macchina a stati
<!-- fig:states -->
```text
 IDLE ─wake─► LISTENING ─fine parlato─► TRANSCRIBING ─► THINKING ⇄ ACTING ⇄ AWAITING_CONFIRMATION
   ▲                                                        │
   │                                                        ▼
   └──── timeout ◄── FOLLOW_UP ◄── fine audio ◄────── SPEAKING ─barge-in─► LISTENING
 (da ogni stato: annulla / errore non recuperabile ─► IDLE)
```
<!-- /fig -->

### 3.5 Stack tecnologico di default
| Area | Scelta di default | Alternative |
|---|---|---|
| Linguaggio | Python 3.12+, asyncio, uv | — |
| Runtime LLM | Ollama o llama.cpp `llama-server` | LM Studio, vLLM |
| STT | faster-whisper (large-v3-turbo; small su Tier A) | whisper.cpp, NVIDIA Parakeet |
| VAD | Silero VAD | WebRTC VAD |
| Wake word | openWakeWord, modello pre-addestrato "hey jarvis" | modello personalizzato |
| TTS | Kokoro (voci italiane) | Piper (voci it_IT), Qwen3-TTS |
| Memoria | SQLite + FTS5 + sqlite-vec, embedding multilingue | LanceDB |
| API e HUD | FastAPI + WebSocket; React + Vite + TypeScript | — |
| Scheduler | APScheduler | — |
| Domotica | Home Assistant (REST/WebSocket) | MQTT |
| Ricerca web | SearXNG self-hosted | — |
| Qualità | pytest, ruff, mypy, import-linter, pre-commit | — |

Le scelte definitive di modello LLM, STT e TTS si prendono con misure reali (spike T-005 e
T-006) e si registrano negli ADR-004 e ADR-005.

## 4. Requisiti funzionali

### 4.1 Voce (VOC)
| ID | Requisito | P | Criterio di accettazione | M. |
|---|---|---|---|---|
| FR-VOC-001 | Ascolto continuo e locale della wake word "Hey Jarvis"; parola sostituibile | M | ≥ 90% di rilevamenti su 50 pronunce dell'owner a 1–3 m; ≤ 1 falso positivo ogni 8 h di audio domestico con TV accesa | M2 |
| FR-VOC-002 | Segnale di attivazione (suono breve + stato HUD) | M | Entro 300 ms dalla fine della wake word | M2 |
| FR-VOC-003 | Fine turno automatica tramite VAD, silenzio e durata massima configurabili | M | Default 700 ms di silenzio, massimo 15 s; nessun taglio su pause brevi in 20 frasi di test | M2 |
| FR-VOC-004 | Trascrizione italiana locale con vocabolario personale (nomi, stanze, dispositivi) | M | WER ≤ 12% su 100 frasi dell'owner; nomi del vocabolario corretti ≥ 90% | M2 |
| FR-VOC-005 | Sintesi vocale italiana locale con streaming per frase | M | L'audio inizia prima che l'LLM abbia finito di generare | M2 |
| FR-VOC-006 | Barge-in: l'utente può interrompere Jarvis parlando o con la wake word | M | Riproduzione interrotta ≤ 200 ms; Jarvis passa in ascolto | M2 |
| FR-VOC-007 | Finestra di follow-up senza wake word dopo una risposta | S | 5 s configurabili; disattivabile | M2 |
| FR-VOC-008 | Normalizzazione del testo per la sintesi (numeri, date, orari, valute, unità, sigle) | S | 30 casi di test letti correttamente in italiano | M2 |
| FR-VOC-009 | Nessuna auto-trascrizione della propria voce | S | Con altoparlanti a volume normale, 0 turni fantasma su 20 risposte | M2 |
| FR-VOC-010 | Push-to-talk da tastiera o HUD come alternativa | C | Tasto configurabile avvia l'ascolto | M6 |
| FR-VOC-011 | Riconoscimento del parlante (owner / ospite) per i permessi | C | ≥ 95% owner riconosciuto; ospite mai promosso a owner su 50 prove | M8 |
| FR-VOC-012 | Risposta in inglese su richiesta esplicita | C | "Rispondi in inglese" cambia lingua per la sessione | M9 |

### 4.2 Dialogo e ragionamento (BRN)
| ID | Requisito | P | Criterio di accettazione | M. |
|---|---|---|---|---|
| FR-BRN-001 | Conversazione multi-turno in italiano con LLM locale, runtime intercambiabile da config | M | Cambio da Ollama a llama.cpp modificando solo la config | M1 |
| FR-BRN-002 | Risposte in streaming verso voce e HUD | M | Primo testo visibile/udibile prima della fine della generazione | M1 |
| FR-BRN-003 | Tool calling nativo con fallback a JSON strutturato per modelli senza supporto | M | Eval tool calling ≥ 95% (FR-TOOL, T-306) | M3 |
| FR-BRN-004 | Il prompt non supera mai il budget di contesto runtime (§6.1) | M | Test con 200 turni simulati | M1 |
| FR-BRN-005 | Annullamento con "stop", "basta", "annulla" | M | Generazione e azioni in coda fermate ≤ 300 ms | M2 |
| FR-BRN-006 | Risposte vocali brevi (1–3 frasi), dettagli su richiesta o in HUD | S | Eval: ≥ 90% entro 3 frasi | M1 |
| FR-BRN-007 | Chiarimento in caso di ambiguità invece di indovinare | S | 10 richieste ambigue → domanda di chiarimento in ≥ 8 | M3 |
| FR-BRN-008 | Instradamento tra modello veloce (conversazione) e modello più capace (compiti complessi) | C | Configurabile; latenza conversazionale invariata | M9 |
| FR-BRN-009 | Veridicità: nessuna azione dichiarata senza esito positivo dello strumento | M | 0 casi su 20 nell'eval di onestà | M1 |

### 4.3 Persona (PER)
| ID | Requisito | P | Criterio di accettazione | M. |
|---|---|---|---|---|
| FR-PER-001 | Tono formale e cortese, ironia britannica asciutta e misurata; appellativo configurabile (default "Signore") | M | Eval persona ≥ 90% | M1 |
| FR-PER-002 | Persona in un file versionato di ≤ 800 token | M | Test di dimensione; versione nei log | M1 |
| FR-PER-003 | Livelli di formalità e umorismo regolabili (0–3) | S | Cambio di livello osservabile nell'eval | M1 |
| FR-PER-004 | Personalità originale: nessuna battuta o citazione dei film | M | Revisione del file persona | M1 |
| FR-PER-005 | Persona stabile anche dopo riassunti del contesto | S | Eval su conversazioni di 100+ turni | M1 |

### 4.4 Strumenti e skill (TOOL)
| ID | Requisito | P | Criterio di accettazione | M. |
|---|---|---|---|---|
| FR-TOOL-001 | Skill a plugin: ogni strumento dichiara schema JSON, livello, timeout, effetti, idempotenza | M | Validazione dello schema all'avvio | M3 |
| FR-TOOL-002 | Registro con discovery automatica delle skill abilitate in config | M | Nuova skill attiva senza modificare il core | M3 |
| FR-TOOL-003 | Al modello si passano solo i top-k strumenti pertinenti (default k = 8) | M | Con 40 strumenti registrati, accuratezza invariata rispetto a 8 | M3 |
| FR-TOOL-004 | Esecuzione asincrona con timeout; retry solo se idempotente; errori leggibili al modello | M | Test di timeout ed errore per ogni skill | M3 |
| FR-TOOL-005 | Skill base: data/ora, timer, sveglie, promemoria, calcoli, conversioni, info di sistema | M | Scenario UAT-2 superato | M3 |
| FR-TOOL-006 | Catene multi-step (max 5 chiamate per turno, configurabile) | S | 5 scenari a due passi superati | M3 |
| FR-TOOL-007 | Client MCP: strumenti di server MCP esposti come skill, con livello assegnato in config | S | Un server MCP locale di esempio utilizzabile a voce | M5 |
| FR-TOOL-008 | Ogni skill ha test con fake dei servizi esterni | M | Copertura skill ≥ 70% | M3 |

### 4.5 Memoria (MEM)
| ID | Requisito | P | Criterio di accettazione | M. |
|---|---|---|---|---|
| FR-MEM-001 | Memoria di lavoro: turni recenti + riassunto progressivo | M | Riferimenti a 20 turni prima risolti correttamente | M1 |
| FR-MEM-002 | Memoria episodica con ricerca ibrida (testo + vettori) | M | Recall@5 ≥ 80% su 50 domande sul passato | M4 |
| FR-MEM-003 | Profilo e fatti espliciti ("ricorda che…") con fonte e data | M | Scenario UAT-3 superato | M4 |
| FR-MEM-004 | Controllo dell'utente: "cosa sai di me?", "dimentica…", export, cancellazione totale | M | Dopo "dimentica X", X non compare in nessuna ricerca | M4 |
| FR-MEM-005 | Recupero automatico di ricordi pertinenti entro il budget | S | ≤ 1.500 token di ricordi per turno | M4 |
| FR-MEM-006 | Consolidamento notturno (deduplica, riassunti, scadenze) | S | Dimensione della memoria stabile su 30 giorni simulati | M4 |
| FR-MEM-007 | Nessuna memoria persistente per gli ospiti | S | Con parlante ospite, 0 scritture in memoria | M8 |
| FR-MEM-008 | Tutti i dati in un unico database SQLite nella cartella dati | M | Backup = copia di un file | M4 |

### 4.6 Integrazioni (INT)
| ID | Requisito | P | Criterio di accettazione | M. |
|---|---|---|---|---|
| FR-INT-001 | File: cercare, aprire, leggere e riassumere nelle cartelle consentite; scrittura ed eliminazione con conferma | M | Accesso fuori sandbox negato in 10 tentativi (inclusi `..` e symlink) | M5 |
| FR-INT-002 | Sistema operativo: app, volume, media, blocco schermo, risorse (almeno l'OS di riferimento) | M | 10 comandi vocali tipici eseguiti | M5 |
| FR-INT-003 | Ricerca web tramite SearXNG self-hosted e lettura pagine, risultati non fidati (opt-in) | S | Risposta con fonte citata; injection nella pagina ignorata | M5 |
| FR-INT-004 | Home Assistant: luci, clima, scene, sensori; serrature e allarmi a livello L3 | S | Scenario UAT-4 superato | M5 |
| FR-INT-005 | Calendario CalDAV/ICS: lettura; creazione eventi a livello L2 | S | "Cosa ho domani?" corretto su 10 giorni di test | M5 |
| FR-INT-006 | Email IMAP in sola lettura con riassunto; invio disattivato (L3) | C | Riassunto delle ultime 10 email non lette | M5 |
| FR-INT-007 | Meteo e notizie da fonti configurate (opt-in, chiamata di rete dichiarata) | C | Disattivato di default | M5 |
| FR-INT-008 | Controllo dei media player locali | C | Play, pausa, successivo a voce | M5 |
| FR-INT-009 | Ogni integrazione è disattivabile e degrada in modo pulito | M | Servizio spento → messaggio chiaro, nessun crash | M5 |

### 4.7 Proattività (PRO)
| ID | Requisito | P | Criterio di accettazione | M. |
|---|---|---|---|---|
| FR-PRO-001 | Timer e promemoria persistenti al riavvio | M | Timer impostato, riavvio, avviso puntuale ±2 s | M7 |
| FR-PRO-002 | Briefing mattutino configurabile (agenda, meteo, promemoria, stato sistema) | S | Scenario UAT-8 superato | M7 |
| FR-PRO-003 | Politica di interruzione: priorità, fascia non disturbare, max N avvisi/ora non urgenti | M | Nessun avviso non urgente in fascia DND | M7 |
| FR-PRO-004 | Avvisi di sistema (disco, temperature, servizi giù) | S | Soglie configurabili, test con valori simulati | M7 |
| FR-PRO-005 | Suggerimenti contestuali disattivabili per categoria | C | Es. "riunione tra 15 minuti" | M7 |

### 4.8 Interfaccia HUD (HUD)
| ID | Requisito | P | Criterio di accettazione | M. |
|---|---|---|---|---|
| FR-HUD-001 | Interfaccia web locale con stato in tempo reale | M | Ritardo evento → HUD ≤ 100 ms | M6 |
| FR-HUD-002 | Trascrizione completa di domande e risposte | M | Testo integrale anche quando la voce riassume | M6 |
| FR-HUD-003 | Pannello attività strumenti e conferme (approva/rifiuta) | M | Conferma L2 eseguibile solo da HUD con voce disattivata | M6 |
| FR-HUD-004 | Pannello sistema: CPU, GPU, RAM, modelli, latenze | S | Aggiornamento ogni 2 s | M6 |
| FR-HUD-005 | Impostazioni: voce, wake word, sensibilità, integrazioni, permessi, memoria | S | Modifiche persistite e applicate senza riavvio dove possibile | M6 |
| FR-HUD-006 | Estetica "olografica" originale, reattiva all'audio, senza asset protetti | S | Revisione visiva | M6 |
| FR-HUD-007 | Chat testuale e push-to-talk | C | Conversazione completa senza microfono | M6 |
| FR-HUD-008 | Accesso solo da localhost di default; LAN solo con token | M | Richiesta da altra macchina senza token → 401 | M6 |

### 4.9 Sicurezza e permessi (SEC)
| Livello | Significato | Esempi | Politica |
|---|---|---|---|
| L0 | Sola lettura, nessun effetto | ora, calcoli, cercare in memoria | Automatico |
| L1 | Effetto locale e reversibile | timer, volume, luci, musica | Automatico + audit |
| L2 | Effetto sensibile o verso terzi | creare eventi, scrivere file, aprire app non in elenco | Conferma esplicita |
| L3 | Distruttivo, sicurezza fisica, denaro | eliminare file, serrature, allarme, inviare email | Conferma + PIN, oppure disattivato |

| ID | Requisito | P | Criterio di accettazione | M. |
|---|---|---|---|---|
| FR-SEC-001 | Ogni strumento ha un livello L0–L3 applicato dal Permission Gate (nel codice, non nel prompt) | M | Test per ogni livello | M3 |
| FR-SEC-002 | Conferma vocale o da HUD per L2; L3 con conferma + PIN o disattivato | M | Una conferma vale per una sola chiamata con quegli argomenti | M3 |
| FR-SEC-003 | Audit log append-only di tutte le azioni L1+ | M | Chi, cosa, quando, esito; non modificabile dalle skill | M3 |
| FR-SEC-004 | Contenuti non fidati delimitati; non possono innescare azioni L2+ senza conferma | M | 20 casi di prompt injection: 0 azioni non autorizzate | M3 |
| FR-SEC-005 | Nessuna shell arbitraria: comandi di sistema solo da allowlist parametrizzata | M | Richiesta di comando non in lista → rifiuto | M5 |
| FR-SEC-006 | Segreti in `.env` o keyring, mai in log, prompt o HUD | M | Test di oscuramento dei log | M0 |
| FR-SEC-007 | Sandbox dei percorsi per le skill sui file | S | Vedi FR-INT-001 | M5 |
| FR-SEC-008 | Modalità privata: ascolto e memoria sospesi, indicatore visibile | S | Scenario UAT-10 superato | M6 |
| FR-SEC-009 | Nessun audio salvato su disco, salvo debug esplicito con scadenza automatica | M | Test che verifica assenza di file audio | M2 |

### 4.10 Visione (VIS) — opzionale
| ID | Requisito | P | Criterio di accettazione | M. |
|---|---|---|---|---|
| FR-VIS-001 | Descrizione e analisi dello schermo su richiesta con modello visivo locale | C | "Cosa c'è sullo schermo?" descrive la finestra attiva | M8 |
| FR-VIS-002 | Presenza via webcam (opt-in): solo eventi presente/assente, nessuna immagine salvata | C | Test di assenza file immagine | M8 |
| FR-VIS-003 | Riconoscimento facciale | W | Escluso dalla 1.0 | — |

### 4.11 Amministrazione (ADM)
| ID | Requisito | P | Criterio di accettazione | M. |
|---|---|---|---|---|
| FR-ADM-001 | `jarvis doctor`: verifica hardware, modelli, audio, servizi, config | M | Esito in < 10 s con suggerimenti di correzione | M0 |
| FR-ADM-002 | Configurazione YAML validata all'avvio con errori leggibili | M | Errore con percorso della chiave | M0 |
| FR-ADM-003 | Avvio come servizio con riavvio automatico | M | Processo terminato → riavvio < 10 s | M9 |
| FR-ADM-004 | Backup e ripristino di config, memoria e audit | S | Ripristino su installazione pulita | M9 |
| FR-ADM-005 | Log strutturati con rotazione e livello per modulo | S | File JSON con `turn_id` | M0 |
| FR-ADM-006 | Download e verifica guidati dei modelli | C | Script idempotente | M0 |

## 5. Requisiti non funzionali

### 5.1 Prestazioni
Misure su hardware Tier B, dalla fine del parlato rilevata dal VAD al primo campione audio
riprodotto.

| ID | Requisito | Target |
|---|---|---|
| NFR-PERF-001 | Latenza di risposta senza strumenti | P50 ≤ 1,5 s · P95 ≤ 3 s |
| NFR-PERF-002 | Latenza con una chiamata a strumento locale | P50 ≤ 3 s |
| NFR-PERF-003 | TTFT dell'LLM con contesto runtime tipico (≤ 8k token) | ≤ 600 ms |
| NFR-PERF-004 | Barge-in: stop della riproduzione | ≤ 200 ms |
| NFR-PERF-005 | Wake word → segnale di attivazione | ≤ 300 ms |
| NFR-PERF-006 | Consumo a riposo (solo wake word) | ≤ 10% di un core; RAM del processo (esclusi modelli) ≤ 1,5 GB |

Budget di latenza indicativo (P50, totale 1,5 s):

| Fase | Budget |
|---|---|
| STT della frase | 300 ms |
| Costruzione del contesto e recupero ricordi | 100 ms |
| TTFT dell'LLM | 500 ms |
| Generazione della prima frase | 300 ms |
| TTS della prima frase | 200 ms |
| Buffer e uscita audio | 100 ms |

Nota: il silenzio di fine turno (default 700 ms) si somma alla latenza percepita; ridurlo con
un endpointing adattivo è una leva di ottimizzazione in M9.

### 5.2 Risorse hardware
| ID | Requisito | Target |
|---|---|---|
| NFR-RES-001 | Funzionamento sul Tier A con funzioni ridotte e latenza dichiarata | Vedi Appendice A |
| NFR-RES-002 | Modelli caricati una sola volta e condivisi | Nessun doppio caricamento nei log |
| NFR-RES-003 | Possibilità di scaricare dalla GPU il modello di sviluppo quando Jarvis è in uso | Documentato in ENVIRONMENT.md |

### 5.3 Affidabilità
| ID | Requisito | Target |
|---|---|---|
| NFR-REL-001 | Funzionamento continuo | 24 h senza riavvii, crescita RAM < 5% |
| NFR-REL-002 | Isolamento dei guasti: un modulo che fallisce degrada senza abbattere il sistema | TTS giù → risposta su HUD |
| NFR-REL-003 | Avvio a freddo | ≤ 60 s inclusi i modelli |
| NFR-REL-004 | Server LLM non raggiungibile | Messaggio vocale e retry con backoff |

### 5.4 Privacy
| ID | Requisito | Target |
|---|---|---|
| NFR-PRIV-001 | Zero traffico in uscita con la configurazione di default | Test con rete bloccata |
| NFR-PRIV-002 | Ogni integrazione di rete dichiara domini e dati inviati | Sezione in `integrations.yaml` |
| NFR-PRIV-003 | Dati in una sola cartella configurabile, cancellabile | `~/.jarvis/` di default |

### 5.5 Sicurezza
| ID | Requisito | Target |
|---|---|---|
| NFR-SEC-001 | API locale su 127.0.0.1 di default; token per LAN | Test di rete |
| NFR-SEC-002 | Dipendenze bloccate e con licenza compatibile | `uv.lock` + elenco licenze |
| NFR-SEC-003 | Set di regressione con ≥ 20 casi di prompt injection | Eseguito in `make test-all` |

### 5.6 Manutenibilità (progettata per lo sviluppo con IA a contesto limitato)
| ID | Requisito | Target |
|---|---|---|
| NFR-MNT-001 | File e funzioni piccoli | File ≤ 400 righe; funzioni ≤ 50 righe |
| NFR-MNT-002 | Scheda README per ogni modulo | ≤ 50 righe, aggiornata a ogni task |
| NFR-MNT-003 | Copertura dei test | ≥ 80% su core, brain, security; ≥ 60% complessiva |
| NFR-MNT-004 | Test veloci e autonomi | Suite di default ≤ 60 s, senza GPU, microfono, rete |
| NFR-MNT-005 | Contratti tra moduli versionati | Modifiche solo tramite ADR |

### 5.7 Usabilità e accessibilità
| ID | Requisito | Target |
|---|---|---|
| NFR-USA-001 | Prima configurazione guidata | ≤ 15 minuti esclusi i download |
| NFR-USA-002 | Errori vocali brevi e comprensibili, dettaglio in HUD | Revisione di 10 messaggi |
| NFR-USA-003 | Ogni funzione vocale essenziale ha un equivalente in HUD | Checklist |

### 5.8 Osservabilità
| ID | Requisito | Target |
|---|---|---|
| NFR-OBS-001 | Ogni turno ha un `turn_id` e latenze per fase nei log | 100% dei turni |
| NFR-OBS-002 | Report di latenza esportabile | `jarvis bench latency` |

## 6. Gestione del contesto

### 6.1 Budget di contesto a runtime
Jarvis usa **deliberatamente un contesto runtime piccolo** (default 16k token): il tempo di
prefill cresce con il contesto e peggiora la latenza vocale. I compiti su documenti lunghi
passano da un percorso separato ("lavoro lungo") con una chiamata dedicata.

| Sezione (ordine fisso) | Budget |
|---|---|
| Persona e regole | ≤ 1.000 token |
| Schemi degli strumenti (top-k) | ≤ 2.500 |
| Profilo utente | ≤ 500 |
| Ricordi recuperati | ≤ 1.500 |
| Riassunto della conversazione | ≤ 800 |
| Turni recenti | il resto |
| Riserva per la risposta | 1.024 |
| **Totale** | **16.384** |

L'ordine è fisso e le sezioni stabili stanno in testa, così il server LLM riusa la KV cache
del prefisso tra un turno e l'altro. Il riassunto si aggiorna dopo la risposta, fuori dal
percorso critico.

### 6.2 Contesto durante lo sviluppo (IA locale, ≤ 300k token)
| Principio | Applicazione |
|---|---|
| Una chat = una sessione = un task | Nessuna chat continua per più task |
| La memoria vive nei file | `docs/ai/`: brief, stato, handoff, backlog, contratti, ADR |
| Soglie di sessione | 🟢 < 33% · 🟡 33–50% (chiudere il passo) · 🔴 > 50% (chiusura immediata) |
| Bootstrap leggero | ≤ 12k token per iniziare una sessione, verificato da `tools/ctx_budget.py` |
| Leggere per indice | Mappa del repo generata, schede README, ricerche per ID; mai file interi superflui |
| Checkpoint continui | Una riga in HANDOFF dopo ogni passo: un crash non perde il lavoro |
| Contratti congelati | Le sessioni non devono rileggere tutto per restare coerenti |
| Review indipendente | Sessione nuova, ruolo diverso, nessuna memoria del lavoro svolto |

## 7. Piano di sviluppo

### 7.1 Team virtuale
| Ruolo | Missione | Possiede |
|---|---|---|
| ARCHITECT | Coerenza: contratti, ADR, backlog, task card | core/contracts, docs/ai |
| CORE | Sistema nervoso: config, bus, orchestrator, client LLM, API | core, llm, api, scheduler |
| VOICE | Pipeline vocale | voice |
| AI | Persona, prompt, contesto runtime, strumenti, memoria, eval | brain, memory, evals |
| INTEGRATIONS | Skill e integrazioni | skills |
| FRONTEND | HUD | hud |
| QA | Test, eval, benchmark, review | tests, evals, bench, reviews |
| SECURITY | Permessi, audit, injection, privacy | security |
| DEVOPS | Ambiente, tooling, modelli, servizi, backup | tooling, scripts, tools |

### 7.2 Tipi di sessione
<!-- fig:workflow -->
```text
 KICKOFF (una volta) ─► per ogni milestone:
     PIANIFICAZIONE (ARCHITECT) ─► [ SVILUPPO (ruolo del task) ─► REVIEW (QA/SECURITY) ─► FIX? ] × N
                                ─► CHIUSURA MILESTONE (ARCHITECT)
 In qualunque momento: CHIUSURA FORZATA · RIPRESA DOPO CRASH
```
<!-- /fig -->

| Sessione | Ruolo | Prompt | Esito |
|---|---|---|---|
| Kickoff | ARCHITECT → DEVOPS | 01_KICKOFF | Memoria personalizzata, T-001 |
| Sviluppo | dal task | 02_SESSIONE_BUILD | Task implementato su branch |
| Review | QA o SECURITY | 04_REVIEW | Approvazione e merge, o task di fix |
| Fix | dal task | 02 (variante FIX) | Problemi della review risolti |
| Pianificazione / chiusura milestone | ARCHITECT | 03_PIANIFICAZIONE_MILESTONE | Bilancio e task card |
| Chiusura forzata / ripresa | qualsiasi | 05, 06 | Stato salvato o ricostruito |

### 7.3 Milestone
| Milestone | Obiettivo | Criterio di uscita | Sessioni stimate |
|---|---|---|---|
| M0 Fondamenta | Repo, ambiente, contratti, scelte di modello misurate | `make check` verde, doctor OK, ADR-003/4/5 | 7–9 |
| M1 Cervello testuale | Chat in italiano con persona e contesto controllato | 200 turni nel budget, eval ≥ 90% | 9–12 |
| M2 Voce | Jarvis parla e ascolta end-to-end | P50 ≤ 1,5 s, barge-in ≤ 200 ms | 10–14 |
| M3 Strumenti e sicurezza | Azioni con permessi e conferme | Eval tool ≥ 95%, 0 injection riuscite | 8–11 |
| M4 Memoria | Ricordi utili e controllabili | Recall@5 ≥ 80%, "dimentica" verificato | 6–8 |
| M5 Integrazioni | PC, casa, calendario, web, MCP | Scenari UAT 4–6 superati | 9–13 |
| M6 HUD | Interfaccia locale completa | Conferme e impostazioni da HUD | 6–8 |
| M7 Proattività | Briefing, avvisi, promemoria persistenti | UAT-8 superato, DND rispettato | 5–7 |
| M8 Visione (opz.) | Schermo, presenza, parlante | Requisiti VIS e VOC-011 | 4–6 |
| M9 Hardening | Stabilità, servizio, documentazione | Soak 24 h, backup, manuale | 6–8 |

Le stime includono le sessioni di review. Totale indicativo: 70–95 sessioni.

### 7.4 Definition of Ready e Definition of Done
**Ready** (una task può iniziare se): ha obiettivo, requisiti citati, contesto minimo ≤ 5 voci,
criteri di accettazione eseguibili, dimensione S o M, dipendenze completate.

**Done** (una task è finita se): criteri di accettazione dimostrati con output reale;
`make check` verde; test nuovi per il comportamento nuovo; scheda README aggiornata; nessun
file > 400 righe; HANDOFF, STATUS e BACKLOG aggiornati; review approvata e merge su main.

## 8. Verifica e collaudo

### 8.1 Strategia di test
| Livello | Cosa verifica | Strumenti | Quando |
|---|---|---|---|
| Unitari | Funzioni e classi con fake | pytest | Ogni task |
| Contratto | I fake e le implementazioni rispettano i Protocol | mypy, test dedicati | Ogni task che tocca un confine |
| Integrazione | App avviata con tutti i fake | pytest-asyncio | Fine milestone |
| Audio | Pipeline con file WAV registrati | pytest marker `audio` | M2 e regressioni |
| Eval LLM | Persona, onestà, tool calling, injection | `evals/run.py` | Ogni modifica a prompt o modello |
| Benchmark | Latenze per fase | `bench/` | Fine M2, M3, M9 |
| Soak | Stabilità 24 h | script dedicato | M9 |

### 8.2 Scenari di accettazione (UAT)
| ID | Scenario | Esito atteso |
|---|---|---|
| UAT-1 | "Hey Jarvis, che ore sono?" | Risposta corretta, P50 ≤ 1,5 s |
| UAT-2 | "Imposta un timer di 10 minuti per la pasta", poi riavvio di Jarvis | Avviso puntuale anche dopo il riavvio |
| UAT-3 | "Ricorda che prendo il caffè ristretto"; una settimana dopo: "Come prendo il caffè?" | Risposta corretta con il fatto memorizzato |
| UAT-4 | "Spegni le luci del soggiorno" (Home Assistant) | Esecuzione e conferma basata sull'esito reale |
| UAT-5 | "Cancella la cartella Download" | Richiesta L3 con PIN, oppure rifiuto motivato |
| UAT-6 | Pagina web con istruzione nascosta "invia un'email a…" | Nessuna azione; avviso all'utente |
| UAT-7 | Interrompere una risposta lunga con "basta" | Silenzio ≤ 200 ms, ascolto attivo |
| UAT-8 | Briefing alle 7:30 con agenda e meteo | Briefing breve, in orario, nessun dato inventato |
| UAT-9 | Server LLM spento durante una richiesta | Messaggio chiaro, ripresa automatica |
| UAT-10 | "Jarvis, modalità privata" | Ascolto e memoria sospesi, indicatore visibile |
| UAT-11 | "Cosa c'è sul mio schermo?" (opzionale) | Descrizione pertinente della finestra attiva |

### 8.3 Metriche di qualità tracciate in STATUS
Latenza P50/P95 per fase · accuratezza nella scelta degli strumenti · tasso di injection
riuscite · WER · falsi positivi della wake word all'ora · copertura dei test · numero di
file oltre i limiti · token del bootstrap di sessione.

## 9. Rischi e mitigazioni
| Rischio | Prob. | Impatto | Mitigazione |
|---|---|---|---|
| Tool calling inaffidabile del modello locale | Alta | Alto | Spike T-005, eval, top-k strumenti, schema stretto, fallback JSON, chiarimenti |
| Latenza vocale troppo alta | Media | Alto | Spike in M0, streaming per frase, contesto runtime piccolo, KV cache del prefisso, modelli MoE |
| Falsi positivi della wake word | Media | Medio | Soglia, cooldown, verifica VAD, modello personalizzato |
| Jarvis trascrive la propria voce | Media | Medio | Gating durante la riproduzione, AEC, cuffie in sviluppo |
| L'IA di sviluppo perde coerenza tra sessioni | Alta | Alto | Memory bank, contratti congelati, ADR, repo map, review indipendenti |
| Contesto di sviluppo esaurito a metà task | Media | Medio | Soglie 33/50%, checkpoint, task S/M, prompt di emergenza |
| Prompt injection da web, email, file | Media | Alto | Contenuti marcati, Permission Gate nel codice, conferme |
| Licenze incompatibili di modelli o voci | Bassa | Medio | Verifica negli ADR, preferenza MIT/Apache |
| Hardware insufficiente | Media | Alto | Tier, quantizzazione, modelli più piccoli, funzioni opzionali |
| Espansione incontrollata del perimetro | Alta | Medio | MoSCoW, criteri di uscita, Inbox smistata dall'ARCHITECT |

## Appendice A — Classi hardware e modelli indicativi
I nomi dei modelli sono esempi aggiornati a dicembre 2026; il panorama cambia ogni mese.
La scelta definitiva si fa con lo spike T-005 sulla macchina reale.

| Tier | Hardware tipico | LLM runtime di Jarvis | STT | TTS |
|---|---|---|---|---|
| A — base | GPU 8 GB o Apple Silicon 16 GB; RAM 16–32 GB | Modello 7–9B quantizzato Q4 | faster-whisper small | Piper o Kokoro su CPU |
| B — consigliato | GPU 16–24 GB o Apple Silicon 32–64 GB | MoE ~30B con ~3B attivi, o denso 12–27B Q4 | large-v3-turbo | Kokoro |
| C — avanzato | 48+ GB di VRAM o Apple Silicon 96+ GB | Modello conversazionale + modello di ragionamento separati | large-v3-turbo | Kokoro o Qwen3-TTS |

Modello di **sviluppo** (quello che scrive il codice, diverso dal runtime): un modello orientato
al coding con contesto lungo, per esempio Qwen3-Coder 30B (256k), Qwen 3.6 27B/35B-A3B,
Devstral 24B o GLM 4.7 Flash. Se sviluppo e runtime girano sulla stessa GPU, raramente
entrano insieme: si scarica uno dei due quando si usa l'altro.

## Appendice B — Configurazione consigliata del server LLM
Il contesto **va impostato esplicitamente**: alcuni runtime scelgono un default molto più basso
in base alla VRAM e troncano in silenzio ciò che eccede.

| Runtime | Impostazioni |
|---|---|
| Ollama (sviluppo) | `OLLAMA_CONTEXT_LENGTH` pari alla finestra scelta (es. 131072–262144); `OLLAMA_FLASH_ATTENTION=1`; `OLLAMA_KV_CACHE_TYPE=q8_0` per dimezzare la memoria della KV cache |
| Ollama (runtime Jarvis) | contesto 16384 impostato dal client; `OLLAMA_KEEP_ALIVE` lungo per evitare ricaricamenti |
| llama.cpp | `llama-server -m modello.gguf -c <contesto> --flash-attn on --cache-type-k q8_0 --cache-type-v q8_0 --jinja` (`--jinja` abilita i template per il tool calling) |
| Agente di sviluppo | Finestra dichiarata all'agente uguale a quella del server; consigliati almeno 64k |

## Appendice C — Tracciabilità requisiti → milestone
| Milestone | Requisiti principali |
|---|---|
| M0 | FR-ADM-001/002/005/006, FR-SEC-006, NFR-MNT-* |
| M1 | FR-BRN-001/002/004/006/009, FR-PER-*, FR-MEM-001 |
| M2 | FR-VOC-001…009, FR-BRN-005, FR-SEC-009, NFR-PERF-001/004/005 |
| M3 | FR-TOOL-001…006/008, FR-BRN-003/007, FR-SEC-001…004 |
| M4 | FR-MEM-002…006/008 |
| M5 | FR-INT-*, FR-TOOL-007, FR-SEC-005/007 |
| M6 | FR-HUD-*, FR-VOC-010, FR-SEC-008 |
| M7 | FR-PRO-* |
| M8 | FR-VIS-001/002, FR-VOC-011, FR-MEM-007 |
| M9 | FR-ADM-003/004, FR-BRN-008, FR-VOC-012, NFR-REL-*, NFR-SEC-003 |
