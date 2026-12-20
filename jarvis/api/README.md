# jarvis.api
> Scheda modulo: ≤ 50 righe. Le altre sessioni leggono QUESTA invece del codice.

**Scopo.** API locale FastAPI + WebSocket per l'HUD (ADR-012). Composizione: `jarvis/hud_app.py`.
**Stato.** in sviluppo — ultimo task: T-601

## API pubblica
```python
# view.py — eventi → stato per il browser (solo RAM, mai audio, segreti oscurati)
PUBLIC_EVENTS; to_wire(event) -> dict
HudView(meta, *, confirm_timeout_s).apply(event) -> dict | None; snapshot(); private; loading
# hub.py — collegamenti: trasmette gli eventi, valida ed esegue i comandi
Hub(bus, view, resolve).start()/aclose()/broadcast(msg)/serve(send, receive)/set_loading(text)
# access.py — AccessPolicy(token=None, dev_origins=()).check(client=, headers=, cookies=) -> None|403|401
# stats.py — StatsReader(base_url, model, *, disk).read()   # CPU, RAM, disco, modelli in VRAM
# server.py — create_api(hub, policy, *, static_dir, stats=None) -> FastAPI
ApiServer(api, *, host, port, token=None).start()/aclose()/url   # stesso event loop
```

## Protocollo `/ws` (tipi lato client: `hud/src/core/protocol.ts`)
- Server → browser: `snapshot` (stato completo), `event` (nome + dati), `stats` (ogni 2 s),
  `rejected` (comando rifiutato, con il motivo).
- Browser → server: `text{text}`, `confirm{call_id, approved, pin?}`, `privacy{on}`, `listen`,
  `cancel`. Campi extra o tipi ignoti → `rejected`.

## Eventi
- Consuma: quelli in `PUBLIC_EVENTS`.
- Produce: `UserTextInput(source="hud")`, `CancelRequested`, `PrivacyChanged`, `ListenRequested`.

## Dipendenze
- interne: `jarvis.core` · esterne: `fastapi` (MIT), `uvicorn`, `websockets` (BSD), `httpx`, `psutil`.

## Limiti noti / TODO
- In locale niente token: conta che `Origin` e `Host` siano quelli dell'HUD. LAN: `api.host` +
  `JARVIS__API__TOKEN`, primo accesso con `?token=…`; traffico in chiaro (HTTP).
- Uso della GPU non disponibile (AMD su Windows): si mostra la VRAM del modello (Ollama).
