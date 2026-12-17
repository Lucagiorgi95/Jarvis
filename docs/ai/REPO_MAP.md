# REPO MAP
> Generato da `tools/repo_map.py` il 2026-12-17 18:13 (dettaglio 1). Non modificare a mano.
> Formato: `file` (righe) — docstring; sotto, simboli pubblici.

## jarvis/
- `jarvis/__init__.py` (4) — J.A.R.V.I.S. Local: assistente personale vocale in italiano, 100% locale.
- `jarvis/app.py` (78) — Composition root: costruisce e collega i moduli. Unico punto che importa tutto.
  - class JarvisApp: async aclose()
  - build_app(cfg)
- `jarvis/app_doctor.py` (233) — `jarvis doctor`: controlli indipendenti dell'ambiente, con suggerimento di correzione.
  - class CheckResult
  - async check_python(cfg)
  - async check_llm_model(cfg)
  - async check_context(cfg)
  - async check_gpu(cfg)
  - async check_audio(cfg)
  - async check_voice_models(cfg)
  - async check_disk(cfg)
  - async check_api_port(cfg)
  - async run_checks(cfg, checks, timeout_s)
  - render(results)
  - exit_code(results)
  - doctor()
- `jarvis/chat.py` (135) — `jarvis chat`: chat da terminale con streaming.
  - class ChatView: async on_event(event)
  - class ChatSession: async ask(text); async cancel(); async command(line)
  - run_chat(cfg)
- `jarvis/cli.py` (85) — Riga di comando `jarvis`.
  - version()
  - doctor()
  - chat(fake)
  - run(fake, voice)
  - main()
- `jarvis/live.py` (110) — Sessione vocale (`jarvis run --voice`): microfono → Jarvis → altoparlante, finché Ctrl+C.
  - class LiveView: async on_event(event)
  - async start_voice(cfg)
  - async run_voice(cfg)
  - run_live(cfg)

## jarvis/api/
- `jarvis/api/__init__.py` (2) — jarvis.api: API locale FastAPI + WebSocket per l'HUD.

## jarvis/brain/
- `jarvis/brain/__init__.py` (2) — jarvis.brain: Persona, prompt versionati e ContextManager.
- `jarvis/brain/context_manager.py` (245) — ContextManager: costruisce i messaggi di ogni turno entro il budget runtime (ADR-004).
  - class SectionCaps
  - class ContextManager: async build(user_text); async record(user_text, assistant_text); folding(); summary(); async wait_background(); async aclose(); async reset(); stats(); async warm_up()
- `jarvis/brain/context_utils.py` (59) — Utilità del ContextManager: data in italiano, troncamento, stima dei messaggi.
  - italian_now(now)
  - truncate_middle(text, max_tokens, count)
  - message_tokens(msg, count)
  - messages_tokens(msgs, count)
  - tools_tokens(tools, count)

## jarvis/brain/prompts/  ❌ manca README.md (scheda modulo)
- `jarvis/brain/prompts/__init__.py` (6) — Prompt versionati di Jarvis (persona, riassunto…).
- `jarvis/brain/prompts/loader.py` (48) — Prompt versionati: file Markdown con intestazione `version`, variabili `$nome`.
  - class Prompt
  - load_prompt(name, directory)

## jarvis/core/
- `jarvis/core/__init__.py` (2) — jarvis.core: Contratti, eventi, errori, config, logging, EventBus e Orchestrator.
- `jarvis/core/bus.py` (173) — EventBus asyncio in-process: publish non bloccante, una coda e un task per sottoscrittore.
  - class Subscription: name(); async unsubscribe()
  - class EventBus: subscribe(event_type, handler); publish(event); async close(timeout_s)
- `jarvis/core/config.py` (203) — Configurazione tipizzata: default.yaml → local.yaml → variabili `JARVIS__SEZIONE__CHIAVE`.
  - class AppSection(_Section)
  - class LLMSection(_Section)
  - class RuntimeContextSection(_Section)
  - class VADSection(_Section)
  - class STTSection(_Section)
  - class TTSSection(_Section)
  - class VoiceSection(_Section)
  - class MemorySection(_Section)
  - class SecuritySection(_Section)
  - class SkillsSection(_Section)
  - class ApiSection(_Section)
  - class IntegrationToggle(_Section)
  - class IntegrationsSection(_Section)
  - class JarvisConfig(BaseSettings): settings_customise_sources(settings_cls, init_settings, env_settings, dotenv_settings, file_secret_settings)
  - load(config_dir)
- `jarvis/core/confirm.py` (117) — Conferme delle azioni L2/L3 (FR-SEC-002, T-303).
  - parse_yes_no(text)
  - summarize(call, spec, level)
  - class ConfirmationDesk: pending(); async request(call, spec, decision); answer(text, via)
- `jarvis/core/contracts.py` (232) — Contratti v1.0 tra i moduli: tipi di dati immutabili e Protocol (CONTRACTS.md §2, §5, §6).
  - class Frozen(BaseModel)
  - class AudioFrame(Frozen)
  - class AudioClip(Frozen): duration_s()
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
  - class LLMClient(Protocol): stream_chat(messages, tools); count_tokens(text)
  - class STTEngine(Protocol): async transcribe(clip)
  - class TTSEngine(Protocol): synthesize(text)
  - class WakeWordDetector(Protocol): score(frame); reset()
  - class VoiceActivityDetector(Protocol): speech_prob(frame); reset()
  - class Skill(Protocol): tools(); async execute(tool, args, ctx)
  - class MemoryStore(Protocol): async add(item); async search(query); async forget(item_id)
  - class PermissionGate(Protocol): async check(call, spec, ctx)
  - class ContextBuilder(Protocol): async build(user_text); async record(user_text, assistant_text)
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
- `jarvis/core/honesty.py` (94) — Filtro in streaming per la linea rossa "mai dichiarare un'azione senza ToolResult" (T-300).
  - class ClaimFilter: feed(delta); flush()
- `jarvis/core/logging.py` (104) — Log strutturati: console leggibile + file JSON con rotazione, livello per modulo.
  - redact_secrets(_logger, _method, event_dict)
  - configure_logging(level)
- `jarvis/core/orchestrator.py` (313) — Orchestrator: possiede lo stato dell'assistente e conduce il turno di dialogo.
  - is_stop_command(text)
  - class Orchestrator: state(); busy(); start(); async stop(); async wait_idle(); async submit(text); async cancel_turn()
- `jarvis/core/states.py` (48) — Stati dell'assistente e transizioni ammesse (CONTRACTS.md §4).
  - class AssistantState(StrEnum)
  - can_transition(old, new)
  - check_transition(old, new)
- `jarvis/core/tool_loop.py` (184) — Ciclo di un turno con strumenti (T-302): LLM → chiamate → risultati → LLM, max N chiamate.
  - decision_messages(system, messages)
  - render_result(result)
  - class ToolLoop: async run(messages, specs, turn_id, emit)

## jarvis/llm/
- `jarvis/llm/__init__.py` (6) — jarvis.llm: client verso il server LLM locale (API compatibile OpenAI).
- `jarvis/llm/echo.py` (35) — EchoLLM: LLM finto per `jarvis chat --fake` (nessun server, risposta deterministica).
  - class EchoLLM: count_tokens(text); async stream_chat(messages, tools)
- `jarvis/llm/openai_compat.py` (264) — Client asincrono per server con API compatibile OpenAI (Ollama, llama.cpp, LM Studio, vLLM).
  - to_wire(msg)
  - tool_to_wire(spec)
  - class OpenAICompatClient: async aclose(); count_tokens(text); async stream_chat(messages, tools)
- `jarvis/llm/smoke.py` (41) — Prova reale del client: `uv run python -m jarvis.llm.smoke "Ciao, chi sei?"`.
  - async run(prompt)

## jarvis/memory/
- `jarvis/memory/__init__.py` (2) — jarvis.memory: Memoria a lungo termine.

## jarvis/scheduler/
- `jarvis/scheduler/__init__.py` (2) — jarvis.scheduler: Promemoria, routine e proattività (APScheduler).

## jarvis/security/
- `jarvis/security/__init__.py` (2) — jarvis.security: Permission Gate L0-L3, conferme, audit log, contenuti non fidati.
- `jarvis/security/audit.py` (99) — Audit log append-only delle azioni L1+ (FR-SEC-003, T-303).
  - class AuditLog: attach(bus, gate); records()
- `jarvis/security/claims.py` (135) — Riconoscimento delle affermazioni d'azione in italiano (linea rossa, T-300).
  - is_action_claim(sentence)
- `jarvis/security/gate.py` (56) — Permission Gate (FR-SEC-001/002, T-303): regole nel codice, non nel prompt.
  - class PolicyGate: async check(call, spec, ctx); pop_decision(call_id); verify_pin(text)

## jarvis/skills/
- `jarvis/skills/__init__.py` (2) — jarvis.skills: strumenti di Jarvis (skill interne e client MCP).
- `jarvis/skills/registry.py` (79) — Registro delle skill: discovery dei moduli in `jarvis/skills/builtin`, validazione all'avvio.
  - class SkillRegistry: tools(); get(tool)
  - available()
  - load_registry(cfg)
- `jarvis/skills/router.py` (171) — ToolRouter (T-302): quali strumenti offrire al modello ed esecuzione sicura delle chiamate.
  - class ToolRouter: use_confirmer(confirm); tools_for(user_text); async execute(call, ctx)
- `jarvis/skills/schema.py` (63) — Sottoinsieme di JSON Schema usato dagli strumenti: validazione degli schemi (all'avvio) e
  - schema_errors(schema)
  - args_errors(schema, args)

## jarvis/skills/builtin/  ❌ manca README.md (scheda modulo)
- `jarvis/skills/builtin/__init__.py` (2) — Skill interne: un modulo per skill, con `create(cfg) -> Skill` (vedi `registry.py`).
- `jarvis/skills/builtin/ping.py` (34) — Skill d'esempio (L0): verifica che il percorso degli strumenti funzioni. Non attiva.
  - class PingSkill: tools(); async execute(tool, args, ctx)
  - create(cfg)

## jarvis/voice/
- `jarvis/voice/__init__.py` (2) — jarvis.voice: Pipeline vocale.
- `jarvis/voice/audio_io.py` (233) — I/O audio: microfono → `AudioFrame`, `AudioClip` → altoparlante, pre-roll.
  - resample(pcm, src_rate, dst_rate)
  - class PreRoll: push(frame); snapshot(); clear()
  - class MicStream: async start(); async stop(); async read()
  - class Speaker: playing(); async start(); async aclose(); play(clip); stop(); async wait_done()
- `jarvis/voice/clauses.py` (75) — Taglio in proposizioni del testo in streaming: il TTS parte alla prima proposizione.
  - class ClauseSplitter: feed(delta); flush(); reset()
- `jarvis/voice/normalize.py` (183) — Normalizzazione del testo per il TTS (FR-VOC-008, ADR-007).
  - normalize_it(text)
- `jarvis/voice/numbers_it.py` (79) — Numeri interi in lettere, in italiano (0 – 999.999.999.999).
  - number_to_words(n)
- `jarvis/voice/pipeline.py` (107) — Pipeline vocale: microfono → wake word / cattura della frase; barge-in e anti-eco.
  - class VoicePipeline: start(); async stop(); async process(frame)
- `jarvis/voice/runtime.py` (123) — Composizione della voce: motori reali (o finti) + microfono, altoparlante e worker.
  - class VoiceEngines
  - load_engines(cfg)
  - class VoiceRuntime: async start(); async aclose()
- `jarvis/voice/sounds.py` (27) — Suoni di sistema generati in codice (nessun asset esterno né protetto da copyright).
  - chime(sample_rate, volume)
- `jarvis/voice/sources.py` (32) — Sorgenti di frame alternative al microfono (file, test, benchmark).
  - async frames_from_pcm(pcm)
- `jarvis/voice/stt.py` (129) — STT: Parakeet TDT 0.6B v3 via onnx-asr su CPU (ADR-005), solo file locali.
  - local_snapshot(cache_dir, repo_id)
  - class ParakeetSTT: warm_up(); async transcribe(clip); close()
  - class SttWorker: start(); async stop()
- `jarvis/voice/tts.py` (193) — TTS: Kokoro v1.0 (kokoro-onnx, CPU) e SpeechWorker che parla per proposizioni (ADR-005).
  - class KokoroTTS: warm_up(voice); async synthesize(text); close()
  - class AudioSink(Protocol): play(clip); stop(); async wait_done()
  - class SpeechWorker: start(); async aclose(); say(text); async stop()
- `jarvis/voice/vad.py` (163) — VAD Silero (ONNX incluso in openwakeword) ed endpointing della frase dell'utente.
  - class SileroVAD: speech_prob(frame); reset()
  - class EndpointState(StrEnum)
  - class Endpointer: arm(preroll); disarm(); async feed(frame); close()
- `jarvis/voice/vocabulary.py` (40) — Correzione a posteriori della trascrizione con il vocabolario personale (FR-VOC-004).
  - apply_vocabulary(text, vocabulary, threshold)
- `jarvis/voice/wake.py` (93) — Wake word: openWakeWord (modelli ONNX inclusi nel pacchetto) + loop con soglia e cooldown.
  - class OpenWakeWordDetector: score(frame); reset()
  - class WakeLoop: async feed(frame); close()

