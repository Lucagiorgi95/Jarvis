# hud
> Interfaccia di Jarvis: React + TypeScript + Vite. Nessuna risorsa esterna (font, script, CDN).

**Scopo.** Mostrare stato, conversazione e attività; comandare Jarvis senza voce.
**Stato.** utilizzabile — ultimo task: T-605. Server e protocollo: `jarvis/api/README.md`.

## Uso
```
npm install && npm run build     # crea hud/dist, servita da `uv run jarvis hud`
npm run lint && npm test
npm run dev                      # sviluppo: richiede JARVIS__API__DEV_ORIGINS='["http://localhost:5173"]'
```

## Struttura
- `src/core/protocol.ts` tipi dei messaggi · `store.ts` riduttore puro (messaggi → stato)
- `src/core/connection.ts` WebSocket con riconnessione · `useJarvis.ts` stato, livello audio, invio
- `src/core/field.ts` matematica e aspetto del nucleo per ogni stato · `labels.ts` testi italiani
- `src/components/` nucleo (canvas), conversazione, scrittura, conferma, attività, sistema

## Scelte
- Il livello audio non passa da React: arriva ~12 volte al secondo e lo legge solo il canvas.
- A riposo il nucleo disegna a 25 fps; con "riduci movimento" di sistema resta fermo.
- Conferma: fuoco iniziale su "No"; si vede l'azione esatta; il tempo scaduto vale come no.
- Tasti: barra spaziatrice parla, Esc ferma, `/` scrive.

## Limiti noti
- Impostazioni e memoria da interfaccia: T-604. Sotto i 700 px attività e sistema sono nascosti.
