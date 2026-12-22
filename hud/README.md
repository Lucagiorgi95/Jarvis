# hud
> Interfaccia di Jarvis: React + TypeScript + Vite. Nessuna risorsa esterna (font, script, CDN).

**Scopo.** Mostrare stato, conversazione e attività; comandare Jarvis senza voce.
**Stato.** utilizzabile — ultimo task: T-607. Server e protocollo: `jarvis/api/README.md`.

## Uso
```
npm install && npm run build     # crea hud/dist, servita da `uv run jarvis hud`
npm run lint && npm test
npm run dev                      # sviluppo: richiede JARVIS__API__DEV_ORIGINS='["http://localhost:5173"]'
```

## Struttura
- `src/core/protocol.ts` tipi dei messaggi · `store.ts` riduttore puro (messaggi → stato)
- `src/core/connection.ts` WebSocket con riconnessione · `useJarvis.ts` stato, livello audio, invio
- `src/core/field.ts` matematica e aspetto del nucleo per ogni stato · `paint.ts` disegno su canvas
- `src/core/turn.ts` scambio in corso (ultima richiesta, strumenti, risposta) · `labels.ts` testi italiani
- `src/components/` nucleo, scambio in corso, scrittura, conferma; pannelli: conversazione, attività, sistema

## Scelte
- Il livello audio non passa da React: arriva ~12 volte al secondo e lo legge solo il canvas.
- Colore: grafite neutra, luce solo nel nucleo, ambra solo quando serve l'utente.
- Anello graduato: livello della voce, lavoro in corso, tempo rimasto per confermare.
- Il nucleo disegna a ~30 fps in azione e ~20 a riposo; con "riduci movimento" non ruota.
- Cronologia e attività si aprono dalla barra; sotto i 1400 px un pannello per volta.
- Conferma: fuoco iniziale su "No"; si vede l'azione esatta; il tempo scaduto vale come no.
- Tasti: barra spaziatrice parla, Esc ferma, `/` scrive.

## Limiti noti
- Impostazioni e memoria da interfaccia: T-604.
