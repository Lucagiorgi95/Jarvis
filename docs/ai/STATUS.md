# STATUS
> Max 1,5k token. Aggiornato a fine di ogni sessione.

Ultimo aggiornamento: 2026-12-17 — sessione #2 (DEVOPS, T-001)

## Milestone corrente
**M0 — Fondamenta** · task completati 1/7 (T-001 ✅)

## Cosa funziona oggi
- Memoria di progetto e profilo utente (appellativo "Signore", integrazioni opt-in, TTS maschile).
- Ambiente misurato: `docs/ai/ENVIRONMENT.md` → **Tier A** (Ryzen 5 3600, 16 GB di RAM,
  RX 6700 10 GB via Vulkan, microfono RØDE NT-USB Mini).
- Nessun codice ancora.

## In lavorazione
- —

## Bloccanti e rischi aperti
| Rischio | Stato | Prossima azione |
|---|---|---|
| Latenza vocale su questo hardware | da misurare | T-005, T-006 |
| Affidabilità del tool calling del modello runtime | da misurare | T-005 |
| GPU AMD senza CUDA: faster-whisper solo su CPU | nuovo | T-006: confronto con whisper.cpp Vulkan |
| Modello dev 36 GB > VRAM+RAM (26 GB): lento, in swap | nuovo | l'utente valuta un modello da 25 GB o più piccolo |
| Contesto Ollama non impostato, KEEP_ALIVE=-1 | nuovo | impostare le variabili (ENVIRONMENT §Problemi) |
| Finestra dev reale 131k, non 300k | nuovo | ARCHITECT: allineare AGENTS.md (Inbox) |
| ripgrep e make mancanti | nuovo | `winget install` prima di T-002 |

## Metriche chiave (ultima misura)
| Metrica | Target | Ultimo valore |
|---|---|---|
| Fine parlato → primo audio (P50) | ≤ 1,5 s | n/d |
| TTFT LLM, contesto 8k | ≤ 600 ms | n/d |
| Selezione corretta degli strumenti | ≥ 95% | n/d |
| Test verdi | 100% | n/d |
| Copertura core/brain/security | ≥ 80% | n/d |

## Prossime sessioni
1. DEVOPS — T-002 scheletro repository (dopo l'installazione di ripgrep e make)
2. CORE — T-003 config e logging
3. AI — T-005 spike LLM · VOICE — T-006 spike voce
