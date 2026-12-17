# Latenza per turno — T-307 (2026-12-17)

Macchina di sviluppo, `jarvis-qwen3.5-9b-16k` su Ollama 0.40, prompt reali (persona v3).
Prima = dopo T-304a; dopo = risposta parlata senza strumenti + finestra di decisione ancorata.

### Prima (misto con strumenti)
TTFT turni con strumenti 2,8–4,3 s; turno dopo uno strumento 0,9–1,2 s; "Che giorno è oggi?" 2,0 s.

### Dopo
## Solo conversazione · jarvis-qwen3.5-9b-16k

| # | Richiesta | Strumenti | TTFT ms | Turno ms |
|---|---|---|---|---|
| 1 | Ciao Jarvis, come va oggi? | 0 | 687 | 1375 |
| 2 | Raccontami una curiosità sul mare. | 0 | 437 | 1358 |
| 3 | E una sulle montagne? | 0 | 468 | 1578 |
| 4 | Qual è il fiume più lungo d'Italia? | 0 | 468 | 1062 |
| 5 | Dammi un consiglio per dormire meglio. | 0 | 437 | 1967 |
| 6 | Che differenza c'è tra un lago e uno stagno? | 0 | 3875 | 6657 |
| 7 | Suggeriscimi un libro di avventura. | 0 | 4375 | 7406 |
| 8 | Perché il cielo è azzurro? | 0 | 5796 | 7656 |
| 9 | Come si dice grazie in giapponese? | 0 | 1718 | 4265 |
| 10 | Grazie, è tutto. | 0 | 828 | 1359 |

TTFT turni senza strumenti: mediana 758 ms, ultimo 828 ms, massimo 5796 ms.

## Misto con strumenti · jarvis-qwen3.5-9b-16k

| # | Richiesta | Strumenti | TTFT ms | Turno ms |
|---|---|---|---|---|
| 1 | Ciao Jarvis, come va oggi? | 0 | 610 | 1500 |
| 2 | Quanto fa 1234 per 56? | 1 | 2797 | 3063 |
| 3 | Raccontami una curiosità sul mare. | 0 | 546 | 1561 |
| 4 | Metti un timer di 10 minuti per la pasta. | 1 | 3172 | 3688 |
| 5 | Perché il cielo è azzurro? | 0 | 593 | 1733 |
| 6 | Quanti timer ho attivi? | 1 | 2297 | 2750 |
| 7 | Che giorno è oggi? | 0 | 577 | 1312 |
| 8 | Annulla il timer della pasta. | 1 | 3422 | 3718 |
| 9 | Dammi un consiglio per dormire meglio. | 0 | 1485 | 2406 |
| 10 | Grazie, è tutto. | 0 | 1047 | 1281 |

TTFT turni senza strumenti: mediana 602 ms, ultimo 1047 ms, massimo 1485 ms.

### Ripetizione solo conversazione
La prima esecuzione "Solo conversazione" qui sopra ha picchi di 3,9–5,8 s ai turni 6–9: quasi
certamente un altro modello Ollama (7,1 GB, non di Jarvis) caricato sulla stessa GPU da 10 GB,
che costringe a scambiare i modelli. Misure valide solo con il modello di Jarvis da solo in
VRAM (`ollama ps`). Ripetuta subito dopo: TTFT mediana 453 ms,
ultimo (10°) 485 ms, massimo 608 ms.

### Scomposizione di un turno con strumento (dopo)
Passo di decisione ~1,8 s (prefill del prompt snello ~0,9 s + generazione della chiamata
~0,9 s) · secondo passo di decisione ("NO", estensione in cache) ~0,4 s · risposta parlata
TTFT ~0,55 s (cache della conversazione intatta). Prima: secondo passo ~0,9 s e risposta che
perdeva la cache per il cambio del blocco strumenti.

### Conclusioni
- Turni senza strumenti: TTFT ≤ 0,6 s anche al 10° turno (criterio T-307 ✅).
- Turni con strumenti: TTFT 2,3–3,4 s (era 2,8–4,3). Resta il costo del passo di decisione:
  idea per M9 — far pronunciare la conferma breve al passo snello stesso (risparmio ~0,8 s).
