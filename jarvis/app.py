"""Composition root: costruisce e collega i moduli. Unico punto che importa tutto."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from jarvis.brain.context_manager import ContextManager
from jarvis.brain.prompts import describe_capabilities, load_prompt, web_limits
from jarvis.core.bus import EventBus
from jarvis.core.config import JarvisConfig
from jarvis.core.contracts import LLMClient, Skill
from jarvis.core.events import AudioLevel
from jarvis.core.orchestrator import Orchestrator
from jarvis.llm.echo import EchoLLM
from jarvis.llm.openai_compat import OpenAICompatClient
from jarvis.security.audit import AuditLog
from jarvis.security.claims import is_action_claim
from jarvis.security.gate import PolicyGate
from jarvis.skills.registry import SkillDeps, SkillRegistry, load_registry
from jarvis.skills.router import ToolRouter
from jarvis.voice.normalize import normalize_it


@dataclass
class JarvisApp:
    cfg: JarvisConfig
    bus: EventBus
    llm: LLMClient
    context: ContextManager
    orchestrator: Orchestrator
    skills: SkillRegistry | None = None

    async def aclose(self) -> None:
        await self.orchestrator.stop()
        if self.skills is not None:
            await self.skills.aclose()  # timer attivi
        await self.context.aclose()
        await self.bus.close()
        if isinstance(self.llm, OpenAICompatClient):
            await self.llm.aclose()


def build_app(
    cfg: JarvisConfig,
    *,
    fake_llm: bool = False,
    voice: bool = False,
    extra_skills: Sequence[Skill] = (),
) -> JarvisApp:
    """Crea bus, LLM, ContextManager e Orchestrator (da chiamare dentro l'event loop)."""
    bus = EventBus(log_events=False, droppable=(AudioLevel,))
    llm: LLMClient = EchoLLM() if fake_llm else OpenAICompatClient(cfg.llm)
    registry = load_registry(cfg, SkillDeps(bus=bus), extra_skills)
    persona = load_prompt(
        "persona",
        assistant_name=cfg.app.name,
        user_title=cfg.app.user_title,
        humor_level=cfg.app.humor_level,
        capabilities=describe_capabilities(registry.tools()),
        web_limits=web_limits(registry.tools()),
    )
    context = ContextManager(
        llm, cfg.runtime_context, persona=persona.text, user_title=cfg.app.user_title
    )
    gate = PolicyGate(cfg.security)
    AuditLog(cfg.security.audit_db_path).attach(bus, gate)
    router = ToolRouter(registry, gate=gate)
    decision = load_prompt(
        "tool_decision", assistant_name=cfg.app.name, user_title=cfg.app.user_title
    )
    orchestrator = Orchestrator(
        bus,
        llm,
        context,
        max_tokens=cfg.llm.max_tokens,
        temperature=cfg.llm.temperature,
        speech_text=normalize_it,
        follow_up=voice and cfg.voice.follow_up_s > 0,
        voice_output=voice,
        claim_check=is_action_claim,
        tools=router.tools_for,
        execute_tool=router.execute,
        max_tool_calls=cfg.skills.max_calls_per_turn,
        decision_prompt=decision.text if cfg.skills.decision_pass else None,
        confirm_timeout_s=cfg.security.confirm_timeout_s,
        verify_pin=gate.verify_pin,
    )
    router.use_confirmer(orchestrator.confirmations.request)
    orchestrator.start()
    return JarvisApp(cfg, bus, llm, context, orchestrator, registry)
