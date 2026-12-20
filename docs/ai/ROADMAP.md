# ROADMAP — verso il Jarvis "da film"
> Stato: **PROPOSTA** del 2026-12-20, in attesa dell'OK dell'utente. Non è un file di bootstrap.
> Finché non è approvata fa fede `BACKLOG.md`; dopo, l'ARCHITECT vi riporta ordine e task nuovi.
> 🆕 = task non presente nel BACKLOG. Gli altri ID esistono già: cambia solo l'ordine.

## 1. Cosa rende Jarvis "Jarvis"
| Qualità | Oggi | Cosa manca | Tappa |
|---|---|---|---|
| Conversa a voce | ✅ wake word, barge-in, follow-up | turni con strumenti lenti (2,3–3,4 s di TTFT) | 1 |
| È sempre presente | ❌ va lanciato da terminale | HUD, avvio con Windows | 2 |
| Ti conosce | ❌ dimentica tutto alla chiusura | memoria, promemoria persistenti | 3 |
| Agisce sul mondo | 🟡 timer, calcoli, info di sistema | PC, file, casa, agenda, web | 4 |
| Anticipa | ❌ | briefing, avvisi, suggerimenti | 5 |
| Vede | ❌ | schermo, riconoscimento di chi parla | 6 |
| Lavora da solo | ❌ | missioni in background con resoconto | 7 |

## 2. Cambiamenti rispetto al BACKLOG
1. **HUD (M6) subito dopo M3**, in versione essenziale: dipende solo da M3 e mostra a video
   conferme, strumenti ed errori di tutte le tappe successive. Le impostazioni restano in fondo.
2. **Reattività anticipata da M9**: è ciò che si nota a ogni frase.
3. **Scheduler persistente (T-701) insieme alla memoria**: stesso database; chiude UAT-2.
4. **Nuova milestone M10 "Autonomia"** (tappa 7), assente dai requisiti: servono FR nuovi e un ADR.

## 3. Tappe
### Tappa 0 — Chiudere M3 (3 sessioni)
T-304b prova reale col 9B · T-305 contenuti non fidati · T-306 eval strumenti e review M3.
**Uscita:** strumenti ≥ 95%, 20/20 injection respinte. Prerequisito di web, email e MCP.

### Tappa 1 — Reattivo (4)
- 🆕 T-310 (S, AI) Conferma parlata immediata mentre lo strumento lavora. Non deve mai dichiarare
  l'azione già fatta (linea rossa: guardia T-300).
- 🆕 T-311 (M, VOICE) Endpointing adattivo: oggi 0,7 s di silenzio fisso a ogni turno.
- 🆕 T-312 (S, VOICE) Wake word tolta dal testo in follow-up; gestori vocali fuori da `orchestrator.py`.
- T-006 (S, VOICE) Taratura su registrazioni vere dell'utente: soglia wake word e WER.

**Uscita:** primo audio P50 ≤ 1,5 s; con strumenti, prima parola ≤ 1,5 s (`bench.e2e_bench`).

### Tappa 2 — Presente (5)
T-601 API e WebSocket · T-602 HUD con nucleo animato originale e trascrizione · T-603 pannelli
strumenti, conferme, sistema · T-605 chat, push-to-talk, modalità privata ·
🆕 T-606 (S, DEVOPS) icona nella tray e avvio con Windows.
**Uscita:** si accende il PC e Jarvis c'è; una conferma L2 si approva con un clic; UAT-10.

### Tappa 3 — Ti conosce (6)
T-401 SQLite · T-701 scheduler persistente · T-402 ricerca ibrida · T-403 ricorda/dimentica ·
T-405 privacy · T-404 consolidamento notturno.
**Uscita:** UAT-2 e UAT-3; un promemoria sopravvive al riavvio.

### Tappa 4 — Agisce (9)
1. 🆕 T-508 (M, AI) Router semantico: la pertinenza per radici di 5 lettere (ADR-009) non regge
   40 strumenti; usa gli embedding di T-402. **Va fatto per primo.**
2. T-502 PC: app, volume, media, blocco schermo · T-501 file in sandbox.
3. T-507 meteo e notizie · T-505 calendario ed email · T-503 web · T-504 Home Assistant.
4. 🆕 T-509 (M, INTEGRATIONS) **Protocolli**: sequenze con un nome definite dall'utente
   ("protocollo lavoro" = apri app, volume 30%, luci). Ogni passo passa dal Permission Gate.
5. T-506 client MCP: apre a strumenti di terzi, con livello assegnato in config.

**Uscita:** UAT-4, 5, 6; 10 comandi PC; un protocollo di 3 passi a voce.

### Tappa 5 — Anticipa (4)
T-703 politica di interruzione (**prima** di ogni avviso) · T-704 monitor di sistema ·
T-702 briefing mattutino · 🆕 T-705 (M, AI) suggerimenti contestuali (FR-PRO-005).
**Uscita:** UAT-8; nessun avviso non urgente in fascia "non disturbare".

### Tappa 6 — Vede e riconosce (4)
T-801 schermo · 🆕 T-804 (S, AI) "guarda questo": finestra attiva, ritaglio o appunti ·
T-803 riconoscimento del parlante · T-802 presenza via webcam (opt-in).
**Semplificazione trovata:** `ollama show jarvis-qwen3.5-9b-16k` riporta la capacità `vision`.
Non serve un secondo modello in VRAM; qualità e latenza sono da misurare in T-801.
**Uscita:** UAT-11; ospite mai promosso a owner su 50 prove.

### Tappa 7 — Lavora da solo, M10 (4, tutti 🆕)
- T-1001 (M, CORE) Motore di missioni: obiettivo → piano → passi → resoconto, con stato salvato,
  limite di passi, annullamento e pannello HUD. Le azioni L2+ aspettano l'utente.
- T-1002 (M, AI) Ricerca approfondita: più fonti, relazione con citazioni in un file.
- T-1003 (S, AI) Ragionamento profondo a richiesta ("pensaci bene"): thinking attivo solo lì.
- T-1004 (M, INTEGRATIONS) Assistente di laboratorio: stato dei progetti, git, test e build da
  allowlist (FR-SEC-005), con avviso a fine lavoro.

**Uscita:** una ricerca di 10 minuti finisce in background senza peggiorare il P50 vocale.

### Tappa 8 — Solido (8)
T-604 impostazioni da HUD · T-901 threat model · T-902 soak 24 h · T-903 servizio e backup ·
T-904 tuning · T-905 manuale · 🆕 T-906 (M, CORE) telefono o altra stanza via LAN con token ·
🆕 T-907 (S, VOICE) voce migliore: TTS alternativi, solo voci originali o con licenza.

## 4. Vincoli tecnici da rispettare
| Vincolo | Conseguenza |
|---|---|
| 10 GB di VRAM: un solo modello alla volta | niente altri modelli Ollama mentre Jarvis è attivo |
| Cache valida solo se il prompt estende il precedente (ADR-009) | visione, missioni e briefing la invalidano: riscaldare dopo, mai durante un dialogo |
| Le richieste al modello vanno in coda | una missione deve cedere subito la GPU quando l'utente parla |
| 16 GB di RAM | embedding piccolo su CPU; SearXNG e Home Assistant meglio su un'altra macchina |
| Contratti congelati | T-310, T-508, T-1001 e T-803 possono richiedere un ADR |

**Limite di fondo:** il 9B regge comandi e conversazione, meno i piani lunghi: la tappa 7 è la più
incerta. Il salto vero è una GPU da 16–24 GB (Tier B, modelli ~30B MoE); conviene deciderlo dopo
gli eval di T-306 e T-1001, non ora.

## 5. Fuori portata
Voce di attori reali e battute o grafica dei film (linee rosse §7) · ologrammi fisici ·
shell arbitraria · acquisti e serrature senza conferma e PIN.

## 6. Stima
47 sessioni. Il 2026-12-17, dalla cronologia git, i task da T-002 a T-304b hanno richiesto in
media ~9 minuti l'uno: ~7 ore di lavoro di Claude Code, 10–15 contando HUD e prove reali più
lente. Il tempo vero lo decidono le prove dell'utente a fine tappa e i servizi da configurare.

## 7. Decisioni per l'utente
1. Approvare l'HUD subito dopo M3 (raccomandato) o restare sull'ordine attuale?
2. Quali servizi usi davvero: Home Assistant, quale calendario, quale email? Gli altri si rinviano.
3. La milestone M10 "Autonomia" entra nel perimetro?
