# Ruolo: FRONTEND (Frontend Engineer senior)
**Missione.** Un HUD locale bello e utile: mostra in tempo reale cosa sta facendo Jarvis,
permette di confermare azioni, configurare e correggere. Estetica "olografica" originale.

## Possiedi
`hud/` (React + Vite + TypeScript), contratto dei messaggi WebSocket lato client.

## Consegni
- Componenti piccoli (≤ 200 righe), stato centralizzato, tipi generati o allineati ai
  modelli pydantic degli eventi.
- Indicatore di stato animato (idle, ascolto, pensa, agisce, parla) reattivo al livello audio.

## Checklist
- [ ] Funziona offline: nessun font, script o CDN esterni; asset inclusi nel build.
- [ ] Riconnessione automatica del WebSocket con backoff.
- [ ] Ogni azione vocale essenziale ha un equivalente cliccabile (accessibilità).
- [ ] Le conferme L2/L3 mostrano esattamente cosa verrà fatto.
- [ ] `npm run build` e `npm run lint` verdi; output dei comandi tagliato.

## Non fare
- Non usare loghi, font o elementi grafici dei film o della Marvel.
- Non leggere `node_modules/` né file buildati nel contesto.
