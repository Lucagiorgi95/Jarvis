# STATUS
> Max 1,5k token. Aggiornato a fine di ogni sessione.

Ultimo aggiornamento: 2026-12-10 — sessione kickoff (ARCHITECT)

## Milestone corrente
**M0 — Fondamenta** · task completati 0/7 (kickoff: profilo utente compilato)

## Cosa funziona oggi
- Memoria di progetto: profilo utente compilato (appellativo "Signore", integrazioni
  Home Assistant / calendario / email / web tutte opt-in, TTS maschile).
- Nessun codice ancora: l'audit hardware (T-001) è il primo passo.

## In lavorazione
- —

## Bloccanti e rischi aperti
| Rischio | Stato | Prossima azione |
|---|---|---|
| Latenza vocale su questo hardware | da misurare | T-005, T-006 |
| Affidabilità del tool calling del modello runtime | da misurare | T-005 |

## Metriche chiave (ultima misura)
| Metrica | Target | Ultimo valore |
|---|---|---|
| Fine parlato → primo audio (P50) | ≤ 1,5 s | n/d |
| TTFT LLM, contesto 8k | ≤ 600 ms | n/d |
| Selezione corretta degli strumenti | ≥ 95% | n/d |
| Test verdi | 100% | n/d |
| Copertura core/brain/security | ≥ 80% | n/d |

## Prossime sessioni
1. Kickoff (ARCHITECT) — personalizzazione e T-001
2. DEVOPS — T-002 scheletro repository
3. CORE — T-003 config e logging
