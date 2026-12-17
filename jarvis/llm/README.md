# jarvis.llm
> Scheda modulo: ≤ 50 righe. Le altre sessioni leggono QUESTA invece del codice.

**Scopo.** Client verso il server LLM locale (API compatibile OpenAI): Ollama, llama.cpp, LM Studio, vLLM.
**Stato.** stabile — ultimo task: T-101

## API pubblica
```python
class OpenAICompatClient:            # implementa contracts.LLMClient
    def __init__(self, cfg: LLMSection, *, transport=None, backoff_s=0.5)
    def stream_chat(messages, tools=None, *, max_tokens=512, temperature=0.6) -> AsyncIterator[LLMChunk]
    def count_tokens(self, text: str) -> int     # stima len/3.5
    async def aclose(self) -> None
def to_wire(msg: ChatMessage) -> dict;  def tool_to_wire(spec: ToolSpec) -> dict
```
`EchoLLM(delay_s=0)` in `echo.py`: LLM finto di `jarvis chat --fake`.
`python -m jarvis.llm.smoke "Ciao"` → risposta reale in streaming con TTFT.

## Comportamento
- Stream SSE: `TextDelta` subito; `ToolCallChunk` ricomposte (argomenti per indice) e
  `StreamDone(usage)` alla fine. Argomenti non JSON → `ExternalServiceError`.
- Timeout: connessione `llm.connect_timeout_s`, primo token `llm.first_token_timeout_s`,
  totale `llm.timeout_s` → `ExternalServiceError(recoverable=True)`.
- Retry (`llm.max_retries`, backoff esponenziale) solo su errori di rete e HTTP
  408/429/5xx prima del primo byte. HTTP 4xx → errore non recuperabile, nessun retry.
- Cancellazione: `aclose()` dello stream o task cancellato → risposta HTTP chiusa subito.
- `llm.disable_thinking` → `reasoning_effort: "none"` (ADR-004).

## Dipendenze
- interne: `jarvis.core` · esterne: `httpx` (BSD)

## Limiti noti / TODO
- `count_tokens` è una stima: llama.cpp `/tokenize` non ancora usato (Ollama non lo espone).
