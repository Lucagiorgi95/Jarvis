# CONTRACTS — interfacce tra moduli
> Versione: **v0.9 (bozza)** → diventa v1.0 "congelata" alla fine di T-004.
> Dopo il congelamento ogni modifica richiede un ADR. Il codice di riferimento è
> `jarvis/core/contracts.py`: questo file ne è il riassunto leggibile (max 3k token).

## 1. Regole
- I moduli dipendono solo da `jarvis.core` (contratti, eventi, errori, config). Mai l'uno dall'altro.
- Tutti i dati che attraversano un confine sono modelli pydantic immutabili (`frozen=True`).
- Ogni evento porta `turn_id` (correlation id del turno) per tracciare latenze e log.
- Le interfacce sono `typing.Protocol`; ognuna ha un fake in `tests/fakes/`.

## 2. Audio
- Formato interno: PCM **16 kHz, mono, int16**. Frame di cattura: **1280 campioni (80 ms)**,
  multiplo richiesto da openWakeWord. Chi usa blocchi diversi (Silero VAD: 512) ribufferizza
  internamente.
- `AudioFrame(pcm: bytes, ts: float)` · `AudioClip(pcm: bytes, sample_rate: int = 16000)`

## 3. Eventi (EventBus, publish/subscribe asincrono)
Base: `Event(id: UUID, ts: datetime, turn_id: UUID | None)`
| Evento | Campi principali | Prodotto da | Consumato da |
|---|---|---|---|
| `WakeWordDetected` | score: float | voice | core, hud |
| `SpeechStarted` / `SpeechEnded` | clip: AudioClip (solo Ended) | voice | core |
| `TranscriptReady` | text, language, confidence | voice | core |
| `UserTextInput` | text, source: cli/hud | api, cli | core |
| `StateChanged` | old: AssistantState, new: AssistantState | core | hud, voice |
| `AssistantTextDelta` | text | core | voice, hud |
| `AssistantMessage` | text, spoken_text | core | memory, hud |
| `ToolCallRequested` | call_id, tool, args | core | security, hud |
| `ConfirmationRequired` | call_id, summary, level | security | voice, hud |
| `ConfirmationResolved` | call_id, approved: bool, via: voice/hud | core, api | security |
| `ToolCallCompleted` | call_id, result: ToolResult | skills | core, hud |
| `SpeakRequest` | text, priority: info/warn/urgent | scheduler, core | voice |
| `PlaybackStarted` / `PlaybackFinished` | — | voice | core |
| `BargeIn` | — | voice | core |
| `CancelRequested` | reason | voice, api | core |
| `ProactiveNotice` | title, body, priority | scheduler | core |
| `ErrorOccurred` | module, message, recoverable: bool | tutti | core, hud |

## 4. Stati dell'assistente
`IDLE → LISTENING → TRANSCRIBING → THINKING ⇄ ACTING → SPEAKING → FOLLOW_UP → IDLE`
- Da qualunque stato: `CancelRequested` o errore non recuperabile → `IDLE`.
- `SPEAKING` + `BargeIn` → stop audio (≤ 200 ms) → `LISTENING`.
- `ACTING` + `ConfirmationRequired` → `AWAITING_CONFIRMATION` → `ACTING` o `THINKING`.
- `FOLLOW_UP`: ascolto senza wake word per N secondi (default 5).

## 5. Interfacce (firme indicative, definitive in T-004)
```python
class LLMClient(Protocol):
    async def stream_chat(
        self,
        messages: list[ChatMessage],
        tools: list[ToolSpec] | None = None,
        *,
        max_tokens: int = 512,
        temperature: float = 0.6,
    ) -> AsyncIterator[LLMChunk]: ...  # LLMChunk: text delta | tool_call | done
    def count_tokens(self, text: str) -> int: ...


class STTEngine(Protocol):
    async def transcribe(
        self, clip: AudioClip, *, language: str = "it", hint: str | None = None
    ) -> Transcript: ...


class TTSEngine(Protocol):
    def synthesize(self, text: str, *, voice: str) -> AsyncIterator[AudioClip]: ...


class WakeWordDetector(Protocol):
    def score(self, frame: AudioFrame) -> float: ...


class VoiceActivityDetector(Protocol):
    def speech_prob(self, frame: AudioFrame) -> float: ...


class Skill(Protocol):
    name: str

    def tools(self) -> list[ToolSpec]: ...
    async def execute(self, tool: str, args: dict[str, Any], ctx: ToolContext) -> ToolResult: ...


class MemoryStore(Protocol):
    async def add(self, item: MemoryItem) -> str: ...
    async def search(
        self, query: str, *, k: int = 5, kinds: set[MemoryKind] | None = None
    ) -> list[MemoryHit]: ...
    async def forget(self, item_id: str) -> bool: ...


class PermissionGate(Protocol):
    async def check(
        self, call: ToolCall, ctx: ToolContext
    ) -> Decision: ...  # allow | confirm | deny


class ContextBuilder(Protocol):  # implementato da brain.ContextManager
    async def build(self, user_text: str, *, tools: list[ToolSpec]) -> list[ChatMessage]: ...
    async def record(self, user_text: str, assistant_text: str) -> None: ...  # dopo la risposta
```

## 6. Strumenti e permessi
`ToolSpec(name, description, parameters: JSONSchema, level: PermissionLevel, side_effects: bool,
idempotent: bool, timeout_s: float = 10)`
`ToolResult(ok: bool, content: str, data: dict | None, untrusted: bool = False, error: str | None)`

| Livello | Significato | Esempi | Politica |
|---|---|---|---|
| **L0** | sola lettura, nessun effetto | ora, calcoli, cercare in memoria | automatico |
| **L1** | effetto reversibile e locale | timer, volume, luce, musica | automatico + audit |
| **L2** | effetto sensibile o verso terzi | creare evento, scrivere file, aprire app sconosciute | conferma esplicita |
| **L3** | distruttivo, sicurezza, denaro | cancellare file, serrature, allarme, inviare email | conferma + PIN, oppure disattivato |

Un turno che contiene contenuti `untrusted=True` alza a **L2** ogni strumento L1 richiesto
nello stesso turno.

## 7. Errori
`JarvisError` → `ConfigError` · `ExternalServiceError(recoverable)` · `PermissionDenied` ·
`ToolTimeout` · `ContractViolation`. I moduli non lasciano uscire eccezioni di librerie terze:
le convertono in questi tipi.
