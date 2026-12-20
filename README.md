# Jarvis

Assistente personale vocale in italiano, 100% locale.

## Avvio

Serve Ollama acceso. Solo la prima volta, per costruire l'interfaccia: `cd hud && npm install && npm run build`.

```
uv run jarvis hud --voice    # interfaccia nel browser, con microfono e voce
uv run jarvis hud --text     # solo scritto, senza microfono né altoparlanti (predefinito)
uv run jarvis run --voice    # solo voce, nel terminale
uv run jarvis doctor         # controlla che ci sia tutto
```

L'interfaccia è su http://127.0.0.1:8765. Ctrl+C nel terminale chiude Jarvis.

Documentazione di progetto: `docs/ai/`.
