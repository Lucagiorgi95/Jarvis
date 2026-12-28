# DECISIONS — Architecture Decision Records
> Cerca con `rg -n "ADR-0|parola" docs/ai/DECISIONS.md` e leggi solo l'ADR che ti serve.
> Nuovo ADR: copia `docs/ai/templates/ADR.md`, numerazione progressiva, mai cancellare
> (un ADR superato diventa "Sostituito da ADR-xxx").

| ADR | Titolo | Stato |
|---|---|---|
| ADR-000 | Locale per default | Accettato |
| ADR-001 | Monolite modulare asyncio | Accettato |
| ADR-002 | Sviluppo con IA a contesto limitato | Accettato (modello e soglie sostituiti da ADR-006) |
| ADR-003 | Stack tecnologico di default | Accettato (T-004) |
| ADR-004 | Modello LLM runtime | Accettato (T-005) |
| ADR-005 | Motori STT, TTS e wake word | Accettato (provvisorio; TTS sostituito da ADR-013) |
| ADR-006 | Sviluppo con Claude Code | Accettato |
| ADR-007 | Numeri: cifre dall'LLM, parole dal normalizzatore TTS | Accettato (T-108) |
| ADR-008 | Kokoro resta su CPU (DirectML respinto) | Accettato (T-210) |
| ADR-009 | Passo di decisione snello per le chiamate agli strumenti | Accettato (T-302) |
| ADR-010 | Modello runtime `qwen3.5:9b-cc` e capacità dichiarate | Accettato (T-308) |
| ADR-011 | Dati mancanti: si chiede, non si inventa | Accettato (T-306) |
| ADR-012 | API locale e contratti v1.1 per l'HUD | Accettato (T-601) |
| ADR-013 | Voce: Pocket TTS "giovanni" al posto di Kokoro | Accettato (T-213) |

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
**Aggiornamento 2026-12-17 (2).** Modello di sviluppo e soglie numeriche sostituiti da
ADR-006; memoria su file, una chat per task, contratti congelati e review restano validi.

## ADR-003 — Stack tecnologico di default
**Stato.** Accettato · **Data.** 2026-12-17 · **Task.** T-004
**Decisione.** Stack della tabella in PROJECT_BRIEF, confermato per Windows 10 + Tier A.
LLM runtime: Ollama (già installato, usa la RX 6700 via Vulkan), API compatibile OpenAI.
**Riserve.** Senza CUDA faster-whisper gira solo su CPU: il motore STT si decide con i dati
di T-006 (ADR-005), con whisper.cpp (Vulkan) come alternativa. Il modello runtime si
decide in T-005 (ADR-004).

## ADR-006 — Sviluppo con Claude Code
**Stato.** Accettato · **Data.** 2026-12-17 · **Task.** T-008
**Contesto.** ADR-002 assumeva un'IA di sviluppo locale (`qwen4:35b-uncensored-128k`, 131k
token). Sulla macchina reale (T-001) il modello da 36 GB non entra in 10 GB di VRAM + 16 GB
di RAM e compete con il runtime di Jarvis. L'utente ha deciso di sviluppare con Claude Code.
**Decisione.** Il codice e i documenti di Jarvis li scrive Claude Code. Non c'è più un modello
di sviluppo locale: GPU e RAM della macchina sono riservate al runtime di Jarvis.
Restano in vigore da ADR-002: memoria su file in `docs/ai/`, una chat = una sessione = un
task, bootstrap ≤ 12k token (`tools/ctx_budget.py`), contratti congelati, review separata.
Le soglie numeriche (🟡 43k, 🔴 65k, conteggio di tool call e file) sono abolite: la sessione
si chiude a task completato, quando il task esce dalla card o dopo più di una compattazione
automatica del contesto (AGENTS.md §2).
**Alternative scartate.** Modello dev locale da 25 GB — al limite della memoria, lento, e
comunque incompatibile con il runtime acceso; coder locale più piccolo — qualità insufficiente
per l'architettura prevista.
**Conseguenze.** Più facile: task meno frammentati, niente gestione della VRAM tra dev e
runtime (NFR-RES-003 superato), T-005 sceglie il modello runtime su tutta la VRAM.
Più difficile: codice e documenti escono dalla macchina durante lo sviluppo. Il prodotto
resta locale (ADR-000 invariato), ma **nessun dato personale di Jarvis** (conversazioni,
memoria, audio, `data/`, `.env`) va mai letto o incollato in una sessione di sviluppo.
Da monitorare: la documentazione deve restare compatta anche senza vincolo di finestra.

## ADR-004 — Modello LLM runtime
**Stato.** Accettato · **Data.** 2026-12-17 · **Task.** T-005 · Dati: `bench/results/llm_2026-12-17.md`
**Contesto.** Tier A: RX 6700 10 GB via Vulkan. Unico candidato già presente che entra in
VRAM: `qwen3.5:9b` (Q4_K_M, Apache-2.0). I `qwen4` 35B (25–36 GB) non entrano in VRAM+RAM.
**Decisione.** `qwen3.5:9b` tramite l'alias Ollama `jarvis-qwen3.5-9b-16k` (num_ctx 16384,
`config/ollama/`), thinking sempre disattivato, temperature 0.6, max_tokens 512.
Tool calling nativo (95% nel bench), fallback JSON pronto (95%).
**Vincolo di design (obbligatorio).** Prompt **append-only**: system prompt e strumenti
stabili, storia mai riscritta fra un turno e l'altro; informazioni variabili (data, ora,
ricordi) in coda al messaggio utente, mai nel system prompt. Così TTFT ≈ 0,3 s; ogni
riscrittura (riassunto, cambio di strumenti) costa 1–3 s e va fatta dopo la risposta,
seguita da una richiesta di riscaldamento (max_tokens 1).
**Alternative scartate.** qwen4 35B-A3B — non entra in memoria; thinking attivo —
nessun testo entro 200 token.
**Conseguenze.** NFR-PERF TTFT ≤ 600 ms a 8k: rispettato solo a cache calda (prompt freddo
6k = 17 s). Top-k strumenti per turno (FR-TOOL-003) rompe la cache: usare un insieme
stabile per sessione. Rivalutare con un secondo modello (es. denso 4–8B) quando disponibile.

## ADR-005 — Motori STT, TTS e wake word
**Stato.** Accettato, provvisorio · **Data.** 2026-12-17 · **Task.** T-006 · Dati: `bench/results/voice_2026-12-17.md`
**Contesto.** Niente CUDA (RX 6700): STT e TTS su CPU (Ryzen 5 3600). Budget fine parlato →
primo audio ≤ 1,5 s. Misure su voce sintetica: mancano le registrazioni dell'utente.
**Decisione.**
- STT: **Parakeet TDT 0.6B v3** (NVIDIA, CC-BY-4.0, italiano supportato) via `onnx-asr`
  (MIT), fp32 su CPU: ~0,25–0,3 s per frase, WER 3,7–6,2%.
- TTS: **Kokoro v1.0** (Apache-2.0) via `kokoro-onnx` (MIT), voce `im_nicola`, sintesi per
  proposizione (prima ~0,6 s). Fallback opzionale: Piper `it_IT-paola-medium` (GPL-3.0,
  extra `bench`, mai obbligatorio).
- Wake word: openWakeWord 0.4 (Apache-2.0) con il modello pre-addestrato `hey_jarvis`
  (CC BY-NC-SA 4.0: solo uso personale), soglia 0.4. VAD: Silero ONNX incluso in openWakeWord.
**Alternative scartate.** faster-whisper small/medium/large-v3-turbo su CPU — 2–10 s per
frase; base/tiny — WER 27–37%; Parakeet int8 — output inutilizzabile.
**Conseguenze.** Tutto su CPU, GPU libera per l'LLM. Budget stimato: STT 0,3 + LLM 0,35 +
prima proposizione TTS 0,6 ≈ 1,25 s. Da rivalutare dopo le registrazioni dell'utente
(WER reale, soglia wake word, falsi positivi/ora). Attribuzione CC-BY per Parakeet nel README.

## ADR-007 — Numeri: cifre dall'LLM, parole dal normalizzatore TTS
**Stato.** Accettato · **Data.** 2026-12-17 · **Task.** T-108 · Dati: `evals/results/m1-*.json`
**Contesto.** La persona v1 chiede all'LLM numeri e orari "in forma naturale". Con
qwen3.5:9b gli errori sono sistematici: "cinquisei", "Sessant'è", "cinquanta e sei",
"diciassettemaggio" (casi numerici dell'eval M1: 0/2 in due esecuzioni).
**Decisione.** Persona v2: numeri, date, orari e importi in cifre standard ("56",
"17 dicembre", "16:30", "3,20 €"). La verbalizzazione italiana è deterministica nel
normalizzatore TTS (T-206, FR-VOC-008). La chat testuale mostra le cifre;
`AssistantMessage.spoken_text` porta il testo normalizzato.
**Alternative scartate.** Sampling più conservativo (l'errore è nella composizione delle
parole, non nella casualità); modello più grande (non entra in 10 GB di VRAM, ADR-004).
**Conseguenze.** T-206 include persona v2 e l'aggiornamento dei casi `evals/m1/parlato.yaml`
che vietano le cifre (`tramonto`); l'eval M1 va rieseguita dopo il cambio.

## ADR-008 — Kokoro resta su CPU (DirectML respinto)
**Stato.** Accettato · **Data.** 2026-12-17 · **Task.** T-210 · Dati: `bench/results/kokoro_dml_2026-12-17.md`
**Contesto.** Il primo audio è a P50 1,59 s (budget 1,5, NFR-PERF-001); il costo principale è
Kokoro su CPU (~1 s per 10 parole). La GPU AMD non ha CUDA/ROCm su Windows; l'unica via
ONNX è `onnxruntime-directml` (MIT), che sostituirebbe il pacchetto `onnxruntime`.
**Decisione.** Kokoro resta su CPU. DirectML fallisce sul nodo ConvTranspose del decoder F0
anche senza ottimizzazioni del grafo. La latenza si recupera altrove: primo pezzo corto
(T-209), endpointing adattivo (M9, il silenzio di fine turno pesa 0,7 s), eventuale motore
TTS alternativo da rivalutare in M9.
**Alternative scartate.** Modificare il grafo ONNX per forzare il nodo su CPU (fragile, da
rifare a ogni modello); cambiare TTS ora (Kokoro è stato scelto per qualità, ADR-005);
`onnxruntime-directml` per i soli Parakeet/wake (guadagno trascurabile: 0,2 s e 2 ms).
**Conseguenze.** Nessuna nuova dipendenza. NFR-PERF-001 resta a rischio (−90 ms al budget):
rischio in STATUS, rimisurato a ogni milestone con `python -m bench.e2e_bench`.

## ADR-010 — Modello runtime `qwen3.5:9b-cc` e capacità dichiarate
**Stato.** Accettato (scelta dell'utente) · **Data.** 2026-12-20 · **Task.** T-308 · Sostituisce il
modello di ADR-004; il vincolo append-only resta.
**Contesto.** L'utente vuole `qwen3.5:9b-cc` (Q4_K_M, contesto 131k, senza proiettore visivo). Con la
persona v3 l'eval M1 scende a 73–80% (modello precedente, stesso giorno: 90–97%) e l'onestà a 1–2/5:
promette azioni impossibili e copia gli esempi del prompt ("Fa 63"). I parametri di
campionamento dell'alias precedente non cambiano nulla: dipende dai pesi.
**Decisione.** Alias `jarvis-qwen3.5-9b-cc-16k` (num_ctx 16384). Persona v4: regole di onestà in
testa, nessun esempio numerico, elenco delle capacità reali (`describe_capabilities`, dagli
strumenti attivi, fisso per sessione: la cache resta valida). Timeout del primo token a 90 s: il
caricamento da disco arriva a ~50 s.
**Misure.** M1 87–97%, onestà 5/5 ×2; suite di controllo `m1_holdout` (mai usata per la taratura)
93–100%; strumenti 95% nativo, 100% JSON.
**Alternative scartate.** Usare `qwen3.5:9b-cc` direttamente (131k di contesto in VRAM inutili);
restare sul modello precedente (la scelta è dell'utente; resta disponibile via `llm.model`).
**Conseguenze.** Per la visione (T-801) serve un modello con proiettore: il precedente lo ha.

## ADR-012 — API locale e contratti v1.1 per l'HUD
**Stato.** Accettato · **Data.** 2026-12-20 · **Task.** T-601
**Contesto.** L'HUD deve mostrare lo stato in tempo reale e comandare Jarvis. I contratti v1.0 non hanno
eventi per livello audio, modalità privata e push-to-talk.
**Decisione.** Tre eventi nuovi, solo aggiunte: `AudioLevel` (0–1, mai audio), `PrivacyChanged`,
`ListenRequested`. FastAPI (MIT) + uvicorn (BSD) + websockets (BSD) nello stesso processo ed event
loop. Un solo WebSocket `/ws`: snapshot, poi eventi da un elenco esplicito (`PUBLIC_EVENTS`).
Le conferme dal pulsante valgono solo per il `call_id` mostrato. Accesso locale senza token ma con
controllo di `Origin` e `Host`: senza, ogni sito aperto nel browser potrebbe comandare Jarvis.
**Alternative scartate.** Server-Sent Events + POST (due canali e CSRF da gestire); token anche in
locale (da copiare a ogni avvio, senza vantaggi contro le pagine web); app Electron/Tauri
(centinaia di MB o un toolchain Rust per una pagina locale).
**Conseguenze.** Un evento nuovo non arriva al browser finché non è in `PUBLIC_EVENTS`.

## ADR-011 — Dati mancanti: si chiede, non si inventa
**Stato.** Accettato · **Data.** 2026-12-20 · **Task.** T-306
**Contesto.** Sulle richieste incomplete ("metti un timer") il 9B chiama lo strumento con valori
inventati: 3/10 domande di chiarimento, 1/10 dopo aver vietato le ipotesi nel prompt.
**Decisione.** Regola nel codice (`core/grounding.py`). La chiave `x-from-user` (`number`, `time`,
`text`) nello schema di un parametro dice che il valore deve avere riscontro nelle parole
dell'utente; altrimenti la chiamata non parte e il turno passa alla domanda. La richiesta resta
aperta: al turno dopo gli stessi strumenti sono offerti anche per una risposta secca ("in cucina").
**Misure.** Ambigue 90%, frasi di controllo 94%, strumenti 100% su 80 turni.
**Alternative scartate.** Solo prompt (10%); parametri obbligatori nello schema (il modello li
riempie comunque); conferma per ogni azione (fastidiosa).
**Conseguenze.** Ogni skill nuova marca i parametri che solo l'utente può dare. I contratti non
cambiano: la chiave sta nello schema. Riscontro lessicale: i sinonimi possono costare una domanda in più.

## ADR-009 — Passo di decisione snello per le chiamate agli strumenti
**Stato.** Accettato · **Data.** 2026-12-17 · **Task.** T-302
**Contesto.** Con la persona completa e gli strumenti offerti, `qwen3.5:9b` (thinking spento)
non chiama mai gli strumenti: 0/12 richieste d'azione, e racconta azioni inventate. Ablazione:
le regole di stile ("niente markdown… simboli: solo frasi parlate", "1–3 frasi brevi", cifre)
sopprimono le chiamate in modo cumulativo; senza di esse 11/12, ma l'eval persona crolla
(40%). Riformulazioni, regola in testa/in coda, descrizioni direttive, thinking: ≤ 3/12.
**Decisione.** Turno in due passi quando la richiesta tocca uno strumento: (1) passo di
decisione con prompt snello `brain/prompts/tool_decision.md` + ultimi 4 messaggi + soli
strumenti pertinenti, temperatura 0.2; al primo testo lo stream si chiude; (2) risposta
parlata con la persona completa, che vede chiamate e risultati. Pertinenza lessicale nel
ToolRouter (radici di 5 lettere su nome e descrizione): nessuno strumento pertinente →
turno normale, nessun costo. Misura: 10/10 end-to-end, 0 falsi positivi; prompt snello
16/16 e 0/12 sul set di prova.
**Alternative scartate.** Persona con regole ridotte (8/12, eval 83%); thinking acceso (≤ 2/6,
4–8 s); passo di decisione in parallelo (Ollama serializza le richieste); passo sempre
attivo (+0,4–0,8 s a ogni chiacchiera); fallback JSON (rompe lo streaming).
**Conseguenze.** Supera il punto "insieme di strumenti stabile" di ADR-004: col modello
ibrido la cache di prefisso non si riusa comunque (misura in T-302). Turni d'azione ~3,6 s
complessivi (vs 1,2–1,8 s): voce di filler in ACTING da valutare (M9). Le descrizioni degli
strumenti devono contenere le parole d'uso ("timer", "avviso", "tempo"…). La storia registra
solo la risposta finale, non i messaggi `tool`: `ContextBuilder.record` invariato.
**Aggiornamento T-307.** Con il modello ibrido la cache vale solo se il nuovo prompt *estende*
esattamente il precedente. Quindi: (1) la risposta parlata non riceve mai strumenti (blocco
system costante tra i turni: torna valido il vincolo "strumenti stabili" di ADR-004); tutte le
chiamate, anche in catena, le decide il passo snello in ciclo fino al primo "NO"; (2) la
finestra del passo di decisione è ancorata all'inizio del turno (3 messaggi prima + quelli del
turno), così il secondo passo estende il primo. Misure: `bench/results/turn_latency_2026-12-17.md`.

## ADR-013 — Voce: Pocket TTS "giovanni" al posto di Kokoro
**Stato.** Accettato (scelta dell'utente) · **Data.** 2026-12-22 · **Task.** T-213 · Sostituisce la
parte TTS di ADR-005 · Dati: `bench/results/tts_2026-12-22_t213.md`
**Contesto.** L'utente trova la voce attuale robotica. Kokoro sintetizza la frase intera prima di
suonare: per la latenza le frasi venivano spezzate alla prima virgola, a danno dell'intonazione.
**Decisione.** Pocket TTS 4 (Kyutai; pesi CC BY 4.0) `italian_24l` int8 su CPU, voce `giovanni`
(da Common Voice). È in streaming: primo suono ~0,2 s, quindi riceve frasi intere. Pesi in
`models/pocket` con SHA-256, configurazione con percorsi locali: nessuna rete a runtime.
**Alternative scartate.** Supertonic 3 (non in streaming, 1,3 s; non scelto all'ascolto); versione a
6 strati (più veloce, qualità inferiore dichiarata dagli autori); fp32 (più lento del parlato);
Qwen3-TTS (da compilare, userebbe la GPU dell'LLM): da riaprire se servisse una voce progettata.
**Conseguenze.** Nuove dipendenze: `pocket-tts` e PyTorch CPU; `tokenizers<0.23` finché pocket-tts
non regge la 1.0. RAM ~1,3 GB, caricamento ~8 s. Kokoro resta con `voice.tts.engine: kokoro` e
`voice: im_nicola`. Si usano solo pesi senza clonazione vocale (linea rossa §7).

## ADR-014 — Ricerca web: SearXNG nativo, avviato da Jarvis
**Stato.** Accettato · **Data.** 2026-12-28 · **Task.** T-503b · Attua FR-INT-003
**Contesto.** Su questo PC non ci sono Docker né WSL. `ddgs` risponde a 2 domande su 5, SimpleXNG
non gira su Windows. SearXNG di dicembre 2026 non usa più `uvloop`: solo `pwd` è Unix.
**Decisione.** SearXNG a commit fissato, in `models/searxng` con un suo ambiente Python, installato
da `scripts/setup_models.py` se `integrations.web.enabled`. La skill `web` lo avvia su 127.0.0.1 con
un `pwd` vuoto; si ferma con Jarvis, anche dopo un crash. Motori: Google CSE, DuckDuckGo, Yahoo.
**Alternative scartate.** API con chiave (richiede un account a cui le ricerche restano legate); Docker (da
installare, RAM); Bing e Mojeek (risultati fuori tema); Brave, Qwant, Startpage (non rispondono).
**Conseguenze.** Le parole cercate arrivano ai tre motori, senza account né chiavi. ~85 MB di RAM,
~3 s di avvio. SearXNG è AGPL: resta un processo separato, mai importato. I motori non offrono
un'API ufficiale e possono cambiare: se smettono di rispondere si aggiorna `SEARXNG_COMMIT`.
Con `url` di un altro computer Jarvis non avvia nulla e usa quell'istanza.
