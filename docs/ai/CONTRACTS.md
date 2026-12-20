# CONTRACTS — interfacce tra moduli
> Versione: **v1.1 (congelata; v1.0 T-004, v1.1 ADR-012, 2026-12-20)**. Ogni modifica richiede un ADR.
> Codice di riferimento: `jarvis/core/contracts.py`, `events.py`, `states.py`, `errors.py`.
> Questo file ne è il riassunto leggibile (max 3k token).

## 1. Regole
- I moduli dipendono solo da `jarvis.core` (contratti, eventi, errori, config). Mai l'uno dall'altro.
- Tutti i dati che attraversano un confine sono modelli pydantic `Frozen` (immutabili,
  campi extra vietati, `bytes` in JSON come base64).
- Ogni evento porta `turn_id` (correlation id del turno) per tracciare latenze e log.
- Le interfacce sono `typing.Protocol` (`runtime_checkable`); ognuna ha un fake in
  `tests/fakes/`, verificato staticamente da `tests/fakes/conformance.py` (mypy --strict).

## 2. Audio
- PCM **16 kHz, mono, int16** (`SAMPLE_RATE`). Frame di cattura: **1280 campioni, 80 ms**
  (`FRAME_SAMPLES`, multiplo richiesto da openWakeWord). Chi usa blocchi diversi
  (Silero VAD: 512) ribufferizza internamente.
- `AudioFrame(pcm: bytes, ts: float)` · `AudioClip(pcm: bytes, sample_rate=16000)` (`.duration_s`)
- `Transcript(text, language="it", confidence: 0..1)`

## 3. Eventi (EventBus, publish/subscribe asincrono)
Base: `Event(id: UUID, ts: datetime UTC, turn_id: UUID | None)`. Registro: `EVENT_TYPES`.
| Evento | Campi | Prodotto da | Consumato da |
|---|---|---|---|
| `WakeWordDetected` | score | voice | core, hud |
| `SpeechStarted` / `SpeechEnded` | clip: AudioClip (solo Ended) | voice | core |
| `TranscriptReady` | text, language, confidence | voice | core |
| `UserTextInput` | text, source: cli/hud | api, cli | core |
| `StateChanged` | old, new: AssistantState | core | hud, voice |
| `AssistantTextDelta` | text | core | voice, hud |
| `AssistantMessage` | text, spoken_text | core | memory, hud |
| `ToolCallRequested` | call_id, tool, args | core | security, hud |
| `ConfirmationRequired` | call_id, summary, level | security | voice, hud |
| `ConfirmationResolved` | call_id, approved, via: voice/hud/cli | core, api | security |
| `ToolCallCompleted` | call_id, result: ToolResult | skills | core, hud |
| `SpeakRequest` | text, priority: info/warn/urgent | scheduler, core | voice |
| `PlaybackStarted` / `PlaybackFinished` | — | voice | core |
| `BargeIn` | — | voice | core |
| `CancelRequested` | reason | voice, api | core |
| `ProactiveNotice` | title, body, priority | scheduler | core |
| `AudioLevel` | source: mic/speaker, level 0–1 | voice | hud |
| `PrivacyChanged` | on | core, api | voice, core, hud |
| `ListenRequested` | — (push-to-talk) | api | voice |
| `ErrorOccurred` | module, message, recoverable | tutti | core, hud |

## 4. Stati dell'assistente (`states.py`)
`IDLE, LISTENING, TRANSCRIBING, THINKING, ACTING, AWAITING_CONFIRMATION, SPEAKING, FOLLOW_UP`
| Da | Verso (oltre a IDLE, sempre ammesso) |
|---|---|
| IDLE | LISTENING (wake word) · THINKING (testo CLI/HUD) · SPEAKING (avviso proattivo) |
| LISTENING | TRANSCRIBING |
| TRANSCRIBING | THINKING |
| THINKING | ACTING · SPEAKING (THINKING → IDLE = risposta solo testo) |
| ACTING | THINKING · AWAITING_CONFIRMATION |
| AWAITING_CONFIRMATION | ACTING · THINKING |
| SPEAKING | FOLLOW_UP · LISTENING (barge-in: stop audio ≤ 200 ms) |
| FOLLOW_UP | LISTENING (ascolto senza wake word per N s, default 5) |
`check_transition(old, new)` solleva `ContractViolation` sulle transizioni vietate.

## 5. Interfacce
```python
class LLMClient(Protocol):          # stream_chat è un async generator: si chiama senza await
    def stream_chat(self, messages: list[ChatMessage], tools: list[ToolSpec] | None = None,
                    *, max_tokens: int = 512, temperature: float = 0.6) -> AsyncIterator[LLMChunk]
    def count_tokens(self, text: str) -> int
# LLMChunk = TextDelta(text) | ToolCallChunk(call: ToolCall, già ricomposta) | StreamDone(
#            finish_reason, prompt_tokens, completion_tokens). Chiudere lo stream = annullare.
class STTEngine(Protocol):
    async def transcribe(self, clip: AudioClip, *, language="it", hint: str | None = None) -> Transcript
class TTSEngine(Protocol):
    def synthesize(self, text: str, *, voice: str) -> AsyncIterator[AudioClip]
class WakeWordDetector(Protocol):   # sincrono: chiamato in executor
    def score(self, frame: AudioFrame) -> float;  def reset(self) -> None
class VoiceActivityDetector(Protocol):
    def speech_prob(self, frame: AudioFrame) -> float;  def reset(self) -> None
class Skill(Protocol):
    name: str
    def tools(self) -> list[ToolSpec]
    async def execute(self, tool: str, args: dict[str, Any], ctx: ToolContext) -> ToolResult
class MemoryStore(Protocol):
    async def add(self, item: MemoryItem) -> str
    async def search(self, query: str, *, k=5, kinds: set[MemoryKind] | None = None) -> list[MemoryHit]
    async def forget(self, item_id: str) -> bool
class PermissionGate(Protocol):
    async def check(self, call: ToolCall, spec: ToolSpec, ctx: ToolContext) -> Decision
class ContextBuilder(Protocol):     # implementato da brain.ContextManager
    async def build(self, user_text: str, *, tools: list[ToolSpec]) -> list[ChatMessage]
    async def record(self, user_text: str, assistant_text: str) -> None   # dopo la risposta
```
Dati: `ChatMessage(role: system/user/assistant/tool, content, tool_calls=(), tool_call_id)` ·
`ToolCall(call_id, tool, args)` · `MemoryKind: fact | preference | episode` ·
`MemoryItem(kind, text, source="conversation", created_at)` · `MemoryHit(id, item, score)`.

## 6. Strumenti e permessi
`ToolSpec(name: snake_case, description, parameters: JSONSchema, level: PermissionLevel,
side_effects=False, idempotent=True, timeout_s=10)`
`ToolResult(ok, content, data: dict | None, untrusted=False, error: str | None)`
`ToolContext(turn_id, untrusted_in_turn=False)` · `Decision(verdict: allow/confirm/deny, level, reason)`

| Livello | Significato | Esempi | Politica |
|---|---|---|---|
| **L0** | sola lettura, nessun effetto | ora, calcoli, cercare in memoria | automatico |
| **L1** | effetto reversibile e locale | timer, volume, luce, musica | automatico + audit |
| **L2** | effetto sensibile o verso terzi | creare evento, scrivere file, aprire app sconosciute | conferma esplicita |
| **L3** | distruttivo, sicurezza, denaro | cancellare file, serrature, allarme, inviare email | conferma + PIN, oppure disattivato |

Un turno con contenuti `untrusted=True` alza a **L2** ogni strumento L1 dello stesso turno
(`ToolContext.untrusted_in_turn`); `Decision.level` riporta il livello effettivo.

## 7. Errori (`errors.py`)
`JarvisError` → `ConfigError(key)` · `ExternalServiceError(service, recoverable)` ·
`PermissionDenied` · `ToolTimeout` · `ContractViolation`. I moduli non lasciano uscire
eccezioni di librerie terze: le convertono in questi tipi.

## Modifiche v0.9 → v1.0
- `stream_chat`/`synthesize`: `def` che restituisce `AsyncIterator` (async generator), non `async def`.
- `PermissionGate.check` riceve anche la `ToolSpec` (serve il livello dichiarato).
- `reset()` su WakeWordDetector e VoiceActivityDetector (stato interno tra un turno e l'altro).
- `LLMChunk` come unione di tre tipi; `Decision` come modello con livello effettivo.
