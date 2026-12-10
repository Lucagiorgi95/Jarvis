# jarvis.<modulo>
> Scheda modulo: ≤ 50 righe. Le altre sessioni leggono QUESTA invece del codice.

**Scopo.** Una frase.
**Stato.** stabile | in sviluppo | sperimentale — ultimo task: T-…

## API pubblica
```python
class Nome:                      # una riga: cosa fa
    async def metodo(self, x: T) -> R: ...
def funzione(a: int) -> str: ...
```

## Eventi
- Consuma: `TranscriptReady`, …
- Produce: `AssistantTextDelta`, …

## Configurazione
| Chiave | Default | Note |
|---|---|---|
| `voice.vad.silence_ms` | 700 | fine turno |

## Dipendenze
- interne: `jarvis.core`
- esterne: `faster-whisper` (MIT)

## Limiti noti / TODO
- …
