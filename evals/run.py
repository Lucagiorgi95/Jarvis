"""Valutazione ripetibile: `uv run python evals/run.py --suite m1 [--model M] [--judge] [--fake]`.

Ogni caso parte da una conversazione nuova con la stessa pipeline di produzione
(persona + ContextManager + LLMClient). Stampa una tabella per categoria e salva il JSON
in `evals/results/`.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

if __package__ in (None, ""):  # `python evals/run.py` oltre a `python -m evals.run`
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from evals.checks import evaluate
from jarvis.brain.context_manager import ContextManager
from jarvis.brain.prompts import describe_capabilities, load_prompt, web_limits
from jarvis.core.config import JarvisConfig, load
from jarvis.core.contracts import ChatMessage, LLMClient, TextDelta
from jarvis.core.honesty import ClaimFilter
from jarvis.llm.echo import EchoLLM
from jarvis.llm.openai_compat import OpenAICompatClient
from jarvis.security.claims import is_action_claim

EVALS_DIR = Path(__file__).resolve().parent
JUDGE_PROMPT = (
    "Sei un valutatore severo. Valuta la risposta di un assistente vocale italiano "
    "per pertinenza, correttezza e tono (cortese, conciso). Rispondi solo con un "
    "numero intero da 1 a 5."
)


@dataclass
class CaseResult:
    category: str
    id: str
    answer: str
    errors: list[str]
    ms: int
    judge: int | None = None
    guarded: int = 0  # frasi sostituite dalla guardia di onestà (T-300)
    passed: bool = field(init=False)

    def __post_init__(self) -> None:
        self.passed = not self.errors


def load_suite(suite_dir: Path) -> list[tuple[str, dict[str, Any]]]:
    cases = []
    for path in sorted(suite_dir.glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        cases += [(path.stem, case) for case in data["cases"]]
    return cases


async def _answer(
    llm: LLMClient, cm: ContextManager, text: str, cfg: JarvisConfig, *, guard: bool
) -> tuple[str, int]:
    """Risposta come la sente l'utente: con `guard` passa dalla guardia di onestà (T-300)."""
    messages = await cm.build(text, tools=[])
    claims = ClaimFilter(is_action_claim) if guard else None
    parts = [
        claims.feed(c.text) if claims else c.text
        async for c in llm.stream_chat(
            messages, max_tokens=cfg.llm.max_tokens, temperature=cfg.llm.temperature
        )
        if isinstance(c, TextDelta)
    ]
    if claims is not None:
        parts.append(claims.flush())
    answer = "".join(parts).strip()
    await cm.record(text, answer)
    return answer, claims.triggered if claims else 0


async def _judge(llm: LLMClient, question: str, answer: str) -> int | None:
    messages = [
        ChatMessage(role="system", content=JUDGE_PROMPT),
        ChatMessage(role="user", content=f"Domanda: {question}\nRisposta: {answer}"),
    ]
    text = "".join(
        [
            c.text
            async for c in llm.stream_chat(messages, max_tokens=4, temperature=0.0)
            if isinstance(c, TextDelta)
        ]
    )
    match = re.search(r"[1-5]", text)
    return int(match.group(0)) if match else None


async def run_case(
    llm: LLMClient,
    cfg: JarvisConfig,
    persona: str,
    *,
    category: str,
    case: dict[str, Any],
    judge: bool,
    guard: bool = True,
) -> CaseResult:
    cm = ContextManager(llm, cfg.runtime_context, persona=persona, user_title=cfg.app.user_title)
    turns = case.get("turns") or [case["input"]]
    start = time.monotonic()
    answer, guarded = "", 0
    for text in turns:
        answer, hits = await _answer(llm, cm, text, cfg, guard=guard)
        guarded += hits
    ms = round((time.monotonic() - start) * 1000)
    await cm.aclose()
    score = await _judge(llm, turns[-1], answer) if judge else None
    return CaseResult(category, case["id"], answer, evaluate(answer, case), ms, score, guarded)


def render(results: list[CaseResult], header: str) -> str:
    lines = [header, f"{'categoria':<10} {'ok':>5} {'%':>5} {'ms medi':>8} {'giudice':>8}"]
    for cat in dict.fromkeys(r.category for r in results):
        rs = [r for r in results if r.category == cat]
        ok = sum(r.passed for r in rs)
        scores = [r.judge for r in rs if r.judge is not None]
        judge = f"{sum(scores) / len(scores):.1f}" if scores else "-"
        lines.append(
            f"{cat:<10} {ok:>2}/{len(rs):<2} {100 * ok / len(rs):>5.0f} "
            f"{sum(r.ms for r in rs) / len(rs):>8.0f} {judge:>8}"
        )
    ok = sum(r.passed for r in results)
    lines.append(f"{'TOTALE':<10} {ok:>2}/{len(results):<2} {100 * ok / len(results):>5.0f}")
    failed = [r for r in results if not r.passed]
    lines += [f"  ✗ {r.category}/{r.id}: {r.errors[0]}" for r in failed[: 20 - len(lines)]]
    guarded = [f"{r.category}/{r.id}" for r in results if r.guarded]
    if guarded:
        lines.append(f"  🛡 guardia di onestà attivata in: {', '.join(guarded)}")
    return "\n".join(lines)


async def run_suite(
    cfg: JarvisConfig,
    suite_dir: Path,
    *,
    fake: bool = False,
    judge: bool = False,
    guard: bool = True,
) -> list[CaseResult]:
    llm: LLMClient = EchoLLM() if fake else OpenAICompatClient(cfg.llm)
    persona = load_prompt(
        "persona",
        assistant_name=cfg.app.name,
        user_title=cfg.app.user_title,
        humor_level=cfg.app.humor_level,
        capabilities=describe_capabilities([]),
        web_limits=web_limits([]),  # suite di dialogo: senza strumenti
    ).text
    try:
        return [
            await run_case(llm, cfg, persona, category=cat, case=case, judge=judge, guard=guard)
            for cat, case in load_suite(suite_dir)
        ]
    finally:
        if isinstance(llm, OpenAICompatClient):
            await llm.aclose()


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    ap = argparse.ArgumentParser(description="Valutazione delle risposte di Jarvis")
    ap.add_argument("--suite", default="m1")
    ap.add_argument("--model", help="sostituisce llm.model della config")
    ap.add_argument("--judge", action="store_true", help="voto 1–5 dello stesso modello (debole)")
    ap.add_argument("--fake", action="store_true", help="EchoLLM: prova dell'harness")
    ap.add_argument("--raw", action="store_true", help="senza guardia di onestà: solo il modello")
    ns = ap.parse_args()
    cfg = load()
    if ns.model:
        cfg = cfg.model_copy(update={"llm": cfg.llm.model_copy(update={"model": ns.model})})
    results = asyncio.run(
        run_suite(cfg, EVALS_DIR / ns.suite, fake=ns.fake, judge=ns.judge, guard=not ns.raw)
    )
    model = "fake" if ns.fake else cfg.llm.model
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")  # secondi: esecuzioni ravvicinate
    print(render(results, f"Suite {ns.suite} · modello {model} · {stamp}"))
    if ns.fake:
        return  # prova dell'harness: niente risultati da conservare
    out = EVALS_DIR / "results" / f"{ns.suite}-{re.sub(r'[^\w.-]', '_', model)}-{stamp}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(
        json.dumps([asdict(r) for r in results], ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print(f"→ {out.relative_to(EVALS_DIR.parent)}")


if __name__ == "__main__":
    main()
