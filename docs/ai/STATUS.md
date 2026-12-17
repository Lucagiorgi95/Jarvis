# STATUS
> Max 1,5k token. Aggiornato a fine di ogni sessione.

Ultimo aggiornamento: 2026-12-17 — sessione #6 (ARCHITECT, T-004)

## Milestone corrente
**M0 — Fondamenta** · task completati 5/8 (T-001…T-004, T-008 ✅)

## Cosa funziona oggi
- Memoria di progetto e profilo utente (appellativo "Signore", integrazioni opt-in, TTS maschile).
- Ambiente misurato: `docs/ai/ENVIRONMENT.md` → **Tier A** (Ryzen 5 3600, 16 GB di RAM,
  RX 6700 10 GB via Vulkan, microfono RØDE NT-USB Mini).
- Sviluppo con Claude Code (ADR-006): il runtime resta locale, GPU tutta per Jarvis.
- Scheletro del repo: pacchetto `jarvis` (9 moduli vuoti), `make check` verde (ruff, mypy,
  import-linter con 3 contratti, pytest, ctx_budget), CLI `jarvis version`, REPO_MAP generata.
- Config tipizzata (`config/default.yaml` → local → .env → env) con `ConfigError` sul percorso;
  log structlog console + JSONL con rotazione e oscuramento dei segreti.
- Contratti v1.0 congelati: eventi, stati, Protocol, errori; fake per ogni Protocol. ADR-003 accettato.

## In lavorazione
- —

## Bloccanti e rischi aperti
| Rischio | Stato | Prossima azione |
|---|---|---|
| Latenza vocale su questo hardware | da misurare | T-005, T-006 |
| Affidabilità del tool calling del modello runtime | da misurare | T-005 |
| GPU AMD senza CUDA: faster-whisper solo su CPU | nuovo | T-006: confronto con whisper.cpp Vulkan |
| Modello dev 36 GB > VRAM+RAM (26 GB): lento, in swap | ✅ superato | ADR-006: sviluppo con Claude Code |
| Flash attention e KV cache Ollama non impostati | aperto | impostarli prima di T-005 (ENVIRONMENT §Problemi) |
| Finestra dev reale 131k, non 300k | ✅ superato | ADR-006: soglie numeriche abolite |
| ripgrep e make mancanti | ✅ risolto | installati via winget |

## Metriche chiave (ultima misura)
| Metrica | Target | Ultimo valore |
|---|---|---|
| Fine parlato → primo audio (P50) | ≤ 1,5 s | n/d |
| TTFT LLM, contesto 8k | ≤ 600 ms | n/d |
| Selezione corretta degli strumenti | ≥ 95% | n/d |
| Test verdi | 100% | 88/88 |
| Copertura core/brain/security | ≥ 80% | n/d |

## Prossime sessioni
1. AI — T-005 spike LLM · VOICE — T-006 spike voce
2. CORE — T-101/T-102 (M1) in parallelo agli spike
