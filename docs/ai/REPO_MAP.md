# REPO MAP
> Generato da `tools/repo_map.py` il 2026-12-17 15:12 (dettaglio 2). Non modificare a mano.
> Formato: `file` (righe) — docstring; sotto, simboli pubblici.

## jarvis/
- `jarvis/__init__.py` (4) — J.A.R.V.I.S. Local: assistente personale vocale in italiano, 100% locale.
- `jarvis/app.py` (51) — Composition root: costruisce e collega i moduli. Unico punto che importa tutto.
  - class JarvisApp: async aclose() -> None
  - build_app(cfg: JarvisConfig, *, fake_llm: bool=False) -> JarvisApp
- `jarvis/app_doctor.py` (233) — `jarvis doctor`: controlli indipendenti dell'ambiente, con suggerimento di correzione.
  - class CheckResult
  - async check_python(cfg: JarvisConfig) -> CheckResult
  - async check_llm_model(cfg: JarvisConfig) -> CheckResult
  - async check_context(cfg: JarvisConfig) -> CheckResult
  - async check_gpu(cfg: JarvisConfig) -> CheckResult
  - async check_audio(cfg: JarvisConfig) -> CheckResult
  - async check_voice_models(cfg: JarvisConfig) -> CheckResult
  - async check_disk(cfg: JarvisConfig) -> CheckResult
  - async check_api_port(cfg: JarvisConfig) -> CheckResult
  - async run_checks(cfg: JarvisConfig, checks: Sequence[Check]=CHECKS, timeout_s: float=8.0) -> list[CheckResult]
  - render(results: Sequence[CheckResult]) -> str
  - exit_code(results: Sequence[CheckResult]) -> int
  - doctor() -> tuple[str, int]
- `jarvis/chat.py` (131) — `jarvis chat`: chat da terminale con streaming.
  - class ChatView: async on_event(event: Event) -> None
  - class ChatSession: async ask(text: str) -> None; async cancel() -> None; async command(line: str) -> bool
  - run_chat(cfg: JarvisConfig, *, fake: bool, read: Callable[[str], str]=input, write: Writer | Non...) -> None
- `jarvis/cli.py` (67) — Riga di comando `jarvis`.
  - version() -> None
  - doctor() -> None
  - chat(fake: bool=typer.Option(False, '--fake', help='LLM finto: nessun server richiesto')) -> None
  - run(fake: bool=typer.Option(False, '--fake', help='LLM finto')) -> None
  - main() -> None

## jarvis/api/
- `jarvis/api/__init__.py` (2) — jarvis.api: API locale FastAPI + WebSocket per l'HUD.

## jarvis/brain/
- `jarvis/brain/__init__.py` (2) — jarvis.brain: Persona, prompt versionati e ContextManager.
- `jarvis/brain/context_manager.py` (245) — ContextManager: costruisce i messaggi di ogni turno entro il budget runtime (ADR-004).
  - class SectionCaps
  - class ContextManager: async build(user_text: str, *, tools: list[ToolSpec]) -> list[ChatMessage]; async record(user_text: str, assistant_text: str) -> None; folding() -> bool; summary() -> str; async wait_background() -> None; async aclose() -> None; async reset() -> None; stats() -> dict[str, int]; async warm_up() -> None
- `jarvis/brain/context_utils.py` (59) — Utilità del ContextManager: data in italiano, troncamento, stima dei messaggi.
  - italian_now(now: datetime) -> str
  - truncate_middle(text: str, max_tokens: int, count: Counter) -> str
  - message_tokens(msg: ChatMessage, count: Counter) -> int
  - messages_tokens(msgs: Sequence[ChatMessage], count: Counter) -> int
  - tools_tokens(tools: Sequence[ToolSpec], count: Counter) -> int

## jarvis/brain/prompts/  ❌ manca README.md (scheda modulo)
- `jarvis/brain/prompts/__init__.py` (6) — Prompt versionati di Jarvis (persona, riassunto…).
- `jarvis/brain/prompts/loader.py` (48) — Prompt versionati: file Markdown con intestazione `version`, variabili `$nome`.
  - class Prompt
  - load_prompt(name: str, directory: Path=PROMPTS_DIR, **variables: object) -> Prompt

## jarvis/core/
- `jarvis/core/__init__.py` (2) — jarvis.core: Contratti, eventi, errori, config, logging, EventBus e Orchestrator.
- `jarvis/core/bus.py` (173) — EventBus asyncio in-process: publish non bloccante, una coda e un task per sottoscrittore.
  - class Subscription: name() -> str; async unsubscribe() -> None
  - class EventBus: subscribe(event_type: type[E] | Literal['*'], handler: Callable[[E], Awaitable[None]], *, name: s...) -> Subscription; publish(event: Event) -> None; async close(timeout_s: float=2.0) -> None
- `jarvis/core/config.py` (196) — Configurazione tipizzata: default.yaml → local.yaml → variabili `JARVIS__SEZIONE__CHIAVE`.
  - class AppSection(_Section)
  - class LLMSection(_Section)
  - class RuntimeContextSection(_Section)
  - class VADSection(_Section)
  - class STTSection(_Section)
  - class TTSSection(_Section)
  - class VoiceSection(_Section)
  - class MemorySection(_Section)
  - class SecuritySection(_Section)
  - class ApiSection(_Section)
  - class IntegrationToggle(_Section)
  - class IntegrationsSection(_Section)
  - class JarvisConfig(BaseSettings): settings_customise_sources(settings_cls: type[BaseSettings], init_settings: PydanticBaseSettingsSource, env_settin...) -> tuple[PydanticBaseSettingsSource, ...]
  - load(config_dir: Path | None=None, *, env_file: Path | None=Path('.env')) -> JarvisConfig
- `jarvis/core/contracts.py` (232) — Contratti v1.0 tra i moduli: tipi di dati immutabili e Protocol (CONTRACTS.md §2, §5, §6).
  - class Frozen(BaseModel)
  - class AudioFrame(Frozen)
  - class AudioClip(Frozen): duration_s() -> float
  - class Transcript(Frozen)
  - class PermissionLevel(IntEnum)
  - class ToolSpec(Frozen)
  - class ToolCall(Frozen)
  - class ToolResult(Frozen)
  - class ToolContext(Frozen)
  - class Decision(Frozen)
  - class ChatMessage(Frozen)
  - class TextDelta(Frozen)
  - class ToolCallChunk(Frozen)
  - class StreamDone(Frozen)
  - class MemoryKind(StrEnum)
  - class MemoryItem(Frozen)
  - class MemoryHit(Frozen)
  - class LLMClient(Protocol): stream_chat(messages: list[ChatMessage], tools: list[ToolSpec] | None=None, *, max_tokens: int=512,...) -> AsyncIterator[LLMChunk]; count_tokens(text: str) -> int
  - class STTEngine(Protocol): async transcribe(clip: AudioClip, *, language: str='it', hint: str | None=None) -> Transcript
  - class TTSEngine(Protocol): synthesize(text: str, *, voice: str) -> AsyncIterator[AudioClip]
  - class WakeWordDetector(Protocol): score(frame: AudioFrame) -> float; reset() -> None
  - class VoiceActivityDetector(Protocol): speech_prob(frame: AudioFrame) -> float; reset() -> None
  - class Skill(Protocol): tools() -> list[ToolSpec]; async execute(tool: str, args: dict[str, Any], ctx: ToolContext) -> ToolResult
  - class MemoryStore(Protocol): async add(item: MemoryItem) -> str; async search(query: str, *, k: int=5, kinds: set[MemoryKind] | None=None) -> list[MemoryHit]; async forget(item_id: str) -> bool
  - class PermissionGate(Protocol): async check(call: ToolCall, spec: ToolSpec, ctx: ToolContext) -> Decision
  - class ContextBuilder(Protocol): async build(user_text: str, *, tools: list[ToolSpec]) -> list[ChatMessage]; async record(user_text: str, assistant_text: str) -> None
- `jarvis/core/errors.py` (40) — Gerarchia degli errori di Jarvis (CONTRACTS.md §7).
  - class JarvisError(Exception)
  - class ConfigError(JarvisError)
  - class ExternalServiceError(JarvisError)
  - class PermissionDenied(JarvisError)
  - class ToolTimeout(JarvisError)
  - class ContractViolation(JarvisError)
- `jarvis/core/events.py` (149) — Eventi dell'EventBus (CONTRACTS.md §3). Immutabili, serializzabili in JSON.
  - class Event(Frozen)
  - class WakeWordDetected(Event)
  - class SpeechStarted(Event)
  - class SpeechEnded(Event)
  - class TranscriptReady(Event)
  - class UserTextInput(Event)
  - class StateChanged(Event)
  - class AssistantTextDelta(Event)
  - class AssistantMessage(Event)
  - class ToolCallRequested(Event)
  - class ConfirmationRequired(Event)
  - class ConfirmationResolved(Event)
  - class ToolCallCompleted(Event)
  - class SpeakRequest(Event)
  - class PlaybackStarted(Event)
  - class PlaybackFinished(Event)
  - class BargeIn(Event)
  - class CancelRequested(Event)
  - class ProactiveNotice(Event)
  - class ErrorOccurred(Event)
- `jarvis/core/logging.py` (104) — Log strutturati: console leggibile + file JSON con rotazione, livello per modulo.
  - redact_secrets(_logger: Any, _method: str, event_dict: MutableMapping[str, Any]) -> MutableMapping[str, Any]
  - configure_logging(level: str='INFO', *, module_levels: Mapping[str, str] | None=None, log_file: Path | No...) -> None
- `jarvis/core/orchestrator.py` (163) — Orchestrator: possiede lo stato dell'assistente e conduce il turno di dialogo.
  - class Orchestrator: state() -> AssistantState; busy() -> bool; start() -> None; async stop() -> None; async wait_idle() -> None; async submit(text: str, *, turn_id: UUID | None=None) -> None; async cancel_turn() -> None
- `jarvis/core/states.py` (48) — Stati dell'assistente e transizioni ammesse (CONTRACTS.md §4).
  - class AssistantState(StrEnum)
  - can_transition(old: AssistantState, new: AssistantState) -> bool
  - check_transition(old: AssistantState, new: AssistantState) -> None

## jarvis/llm/
- `jarvis/llm/__init__.py` (6) — jarvis.llm: client verso il server LLM locale (API compatibile OpenAI).
- `jarvis/llm/echo.py` (35) — EchoLLM: LLM finto per `jarvis chat --fake` (nessun server, risposta deterministica).
  - class EchoLLM: count_tokens(text: str) -> int; async stream_chat(messages: list[ChatMessage], tools: list[ToolSpec] | None=None, *, max_tokens: int=512,...) -> AsyncIterator[LLMChunk]
- `jarvis/llm/openai_compat.py` (264) — Client asincrono per server con API compatibile OpenAI (Ollama, llama.cpp, LM Studio, vLLM).
  - to_wire(msg: ChatMessage) -> dict[str, Any]
  - tool_to_wire(spec: ToolSpec) -> dict[str, Any]
  - class OpenAICompatClient: async aclose() -> None; count_tokens(text: str) -> int; async stream_chat(messages: list[ChatMessage], tools: list[ToolSpec] | None=None, *, max_tokens: int=512,...) -> AsyncIterator[LLMChunk]
- `jarvis/llm/smoke.py` (41) — Prova reale del client: `uv run python -m jarvis.llm.smoke "Ciao, chi sei?"`.
  - async run(prompt: str) -> str

## jarvis/memory/
- `jarvis/memory/__init__.py` (2) — jarvis.memory: Memoria a lungo termine.

## jarvis/scheduler/
- `jarvis/scheduler/__init__.py` (2) — jarvis.scheduler: Promemoria, routine e proattività (APScheduler).

## jarvis/security/
- `jarvis/security/__init__.py` (2) — jarvis.security: Permission Gate L0-L3, conferme, audit log, contenuti non fidati.

## jarvis/skills/
- `jarvis/skills/__init__.py` (2) — jarvis.skills: strumenti di Jarvis (skill interne e client MCP).

## jarvis/voice/
- `jarvis/voice/__init__.py` (2) — jarvis.voice: Pipeline vocale.
- `jarvis/voice/audio_io.py` (233) — I/O audio: microfono → `AudioFrame`, `AudioClip` → altoparlante, pre-roll.
  - resample(pcm: bytes, src_rate: int, dst_rate: int) -> np.ndarray
  - class PreRoll: push(frame: AudioFrame) -> None; snapshot() -> list[AudioFrame]; clear() -> None
  - class MicStream: async start() -> None; async stop() -> None; async read() -> AudioFrame
  - class Speaker: playing() -> bool; async start() -> None; async aclose() -> None; play(clip: AudioClip) -> None; stop() -> None; async wait_done() -> None
- `jarvis/voice/clauses.py` (42) — Taglio in proposizioni del testo in streaming: il TTS parte alla prima proposizione.
  - class ClauseSplitter: feed(delta: str) -> list[str]; flush() -> list[str]; reset() -> None
- `jarvis/voice/sounds.py` (27) — Suoni di sistema generati in codice (nessun asset esterno né protetto da copyright).
  - chime(sample_rate: int=24000, volume: float=0.25) -> AudioClip
- `jarvis/voice/stt.py` (129) — STT: Parakeet TDT 0.6B v3 via onnx-asr su CPU (ADR-005), solo file locali.
  - local_snapshot(cache_dir: Path, repo_id: str) -> Path
  - class ParakeetSTT: warm_up() -> None; async transcribe(clip: AudioClip, *, language: str='it', hint: str | None=None) -> Transcript; close() -> None
  - class SttWorker: start() -> None; async stop() -> None
- `jarvis/voice/tts.py` (161) — TTS: Kokoro v1.0 (kokoro-onnx, CPU) e SpeechWorker che parla per proposizioni (ADR-005).
  - class KokoroTTS: async synthesize(text: str, *, voice: str) -> AsyncIterator[AudioClip]; close() -> None
  - class AudioSink(Protocol): play(clip: AudioClip) -> None; stop() -> None
  - class SpeechWorker: start() -> None; async aclose() -> None; say(text: str) -> None; async stop() -> None
- `jarvis/voice/vad.py` (155) — VAD Silero (ONNX incluso in openwakeword) ed endpointing della frase dell'utente.
  - class SileroVAD: speech_prob(frame: AudioFrame) -> float; reset() -> None
  - class EndpointState(StrEnum)
  - class Endpointer: arm(preroll: list[AudioFrame] | None=None) -> None; disarm() -> None; async feed(frame: AudioFrame) -> EndpointState; close() -> None
- `jarvis/voice/vocabulary.py` (40) — Correzione a posteriori della trascrizione con il vocabolario personale (FR-VOC-004).
  - apply_vocabulary(text: str, vocabulary: list[str], threshold: float=0.85) -> str
- `jarvis/voice/wake.py` (91) — Wake word: openWakeWord (modelli ONNX inclusi nel pacchetto) + loop con soglia e cooldown.
  - class OpenWakeWordDetector: score(frame: AudioFrame) -> float; reset() -> None
  - class WakeLoop: async feed(frame: AudioFrame) -> bool; close() -> None

