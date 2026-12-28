# STATUS
> Max 1,5k token. Aggiornato a fine di ogni sessione.

Ultimo aggiornamento: 2026-12-28 — sessione #45 (T-503b)

## Milestone corrente
**M0 — Fondamenta** · completata (7/8 ✅; T-006 🟡 attende registrazioni dell'utente)
**M1 — Cervello testuale** · completata (8/8 ✅, review `docs/ai/reviews/M1.md`)
**M2 — Voce** · completata (12/13 ✅, T-209 🟡 latenza P50 1,59 s; review `docs/ai/reviews/M2.md`)
**M3 — Strumenti e sicurezza** · completata (review `docs/ai/reviews/M3.md`)
**M6 — HUD** · corrente, anticipata rispetto a M4–M5 (5/6 ✅; resta T-604, impostazioni)

## Cosa funziona oggi
> Dettaglio per task fino a T-212: `docs/ai/archive/STATUS_M0-M2_cosa-funziona.md`.
- **M0** — ambiente Tier A misurato (Ryzen 5 3600, RX 6700 XT Vulkan, RØDE NT-USB Mini);
  `make check` (ruff, mypy, import-linter, pytest, ctx_budget); config tipizzata, structlog
  con segreti oscurati; contratti v1.0 congelati; `jarvis doctor`; `scripts/setup_models.py`.
- **M1** — `jarvis chat`: qwen3.5:9b in streaming (ADR-004), ContextManager append-only
  (TTFT 360–450 ms dal 2° turno), persona v2 con cifre (ADR-007), eval M1 al 93%.
- **M3** — guardia di onestà in streaming (T-300); registro skill da config con schemi validati (T-301); ciclo strumenti con passo di decisione
  snello, 10/10 chiamate corrette su strumenti finti (T-302, ADR-009); Permission Gate L0–L3,
  conferma "sì/no" a voce o testo, audit SQLite append-only (T-303); skill attive: ora/data,
  calcoli, timer con avviso vocale (T-304a); TTFT stabile ~0,45 s fino al 10° turno, turni con
  strumenti 2,3–3,4 s (T-307); promemoria/sveglie e info di sistema (T-304b);
  modello `qwen3.5:9b-cc` con persona v5 (T-308, ADR-010); contenuti esterni delimitati e 20 casi di
  injection (T-305); dati mancanti chiesti, mai inventati (T-306, ADR-011).
- **M6** — `jarvis hud`: nucleo a tutto schermo con anello graduato (voce, lavoro, tempo per confermare),
  scambio in corso al centro, cronologia e attività in pannelli a richiesta (T-607), conferme L2/L3 col pulsante, stato del PC, push-to-talk,
  modalità privata che rilascia il microfono (verificato nel registro di Windows).
- **M5 (anticipo)** — ricerca web opt-in con SearXNG locale avviato da Jarvis: risposte con fonte (T-503b, ADR-014).
- **M2** — `jarvis run --voice`: wake word → VAD → Parakeet → LLM → normalizzatore → Pocket TTS
  "giovanni" in streaming a frasi intere (T-213, ADR-013),
  barge-in, follow-up senza wake word, anti-eco half-duplex, "basta/stop" a voce,
  stato continuo THINKING → SPEAKING. `python -m bench.e2e_bench` misura le latenze.

## In lavorazione
- —

## Bloccanti e rischi aperti
| Rischio | Stato | Prossima azione |
|---|---|---|
| Latenza vocale su questo hardware | P50 1,03 s (budget 1,5) con T-213; con strumenti frase breve a 1,0 s, risposta a ~4,2 s | T-311, poi M9 |
| Dati voce solo sintetici | aperto | l'utente registra frasi e wake word (Inbox) |
| Altri modelli Ollama in VRAM insieme a Jarvis | ✅ segnalato | avviso nel pannello Sistema dell'HUD |
| GPU AMD senza CUDA: faster-whisper solo su CPU | nuovo | T-006: confronto con whisper.cpp Vulkan |
| Modello dev 36 GB > VRAM+RAM (26 GB): lento, in swap | ✅ superato | ADR-006: sviluppo con Claude Code |
| Prompt freddo lento (6k token = 17 s) | nuovo | riscaldamento all'avvio e dopo ogni riassunto (T-105) |
| Finestra dev reale 131k, non 300k | ✅ superato | ADR-006: soglie numeriche abolite |
| ripgrep e make mancanti | ✅ risolto | installati via winget |

## Metriche chiave (ultima misura)
| Metrica | Target | Ultimo valore |
|---|---|---|
| Fine parlato → primo audio (P50 / P95) | ≤ 1,5 s / ≤ 3 s | 1,03 s / 4,39 s; senza strumenti 0,9–1,2 s (T-213) |
| Con strumenti: prima parola (P50 / P95) | ≤ 1,5 s | 1,03 s / 1,07 s; risposta 4,2 s / 5,3 s (T-310) |
| Wake → segnale · barge-in → stop | ≤ 300 · ≤ 200 ms | 156 ms · 0–16 ms (+20 ms blocco) |
| STT per frase (Parakeet, CPU) | — | 0,20 s e2e, WER 3,7% (sintetico) |
| TTS primo suono (Pocket TTS) | — | ~0,2–0,45 s |
| TTFT LLM, contesto 8k | ≤ 600 ms | ~345 ms a cache calda · 16,8 s a freddo |
| Selezione corretta degli strumenti | ≥ 95% | 100% (`evals.run_tools`, 80 turni) |
| Test verdi | 100% | 568/568 (T-503b) + 10 HUD (T-607) |
| Eval M1 (persona/onestà, `evals/run.py --suite m1`) | ≥ 90% | 97% su 37 casi (T-503a; 89% nel giro di T-313: varia), onestà 5/5, cultura generale 7/7 |
| Evento → HUD (P50 / P95) | ≤ 100 ms | 2 / 13 ms (73 eventi) |
| `jarvis hud` con voce: avvio → pronto | — | 49 s; pagina visibile dopo 3 s |
| Copertura core/brain/security | ≥ 80% | n/d |

## Prossime sessioni
1. INTEGRATIONS — T-503c lettura pagine · CORE — T-401 memoria (M4) · VOICE — T-311 endpointing adattivo · FRONTEND — T-604
2. Utente — prova al microfono: `uv run jarvis hud --voice`
