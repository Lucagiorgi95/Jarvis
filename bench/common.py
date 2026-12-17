"""Utilità condivise dagli spike: client OpenAI-compatibile in streaming, mediane, tabelle."""

from __future__ import annotations

import json
import statistics
import time
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any

import httpx


@dataclass
class StreamResult:
    ttft_ms: float | None = None
    total_ms: float = 0.0
    text: str = ""
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    prompt_tokens: int | None = None
    completion_tokens: int | None = None

    @property
    def tokens_per_s(self) -> float | None:
        if not self.completion_tokens or self.ttft_ms is None:
            return None
        gen_s = (self.total_ms - self.ttft_ms) / 1000
        return self.completion_tokens / gen_s if gen_s > 0 else None


def _events(resp: httpx.Response) -> Iterator[dict[str, Any]]:
    for line in resp.iter_lines():
        if line.startswith("data: ") and line != "data: [DONE]":
            yield json.loads(line[6:])


def stream_chat(
    client: httpx.Client,
    model: str,
    messages: list[dict[str, Any]],
    *,
    tools: list[dict[str, Any]] | None = None,
    max_tokens: int = 128,
    think: bool = False,
) -> StreamResult:
    """Una richiesta /v1/chat/completions in streaming; misura TTFT e token/s."""
    body: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "stream": True,
        "max_tokens": max_tokens,
        "temperature": 0.2,
        "stream_options": {"include_usage": True},
    }
    if not think:
        body["reasoning_effort"] = "none"
    if tools:
        body["tools"] = tools
    res, calls = StreamResult(), {}
    start = time.perf_counter()
    with client.stream("POST", "/chat/completions", json=body) as resp:
        resp.raise_for_status()
        for ev in _events(resp):
            if ev.get("usage"):
                res.prompt_tokens = ev["usage"].get("prompt_tokens")
                res.completion_tokens = ev["usage"].get("completion_tokens")
            for choice in ev.get("choices", []):
                delta = choice.get("delta", {})
                if (delta.get("content") or delta.get("tool_calls")) and res.ttft_ms is None:
                    res.ttft_ms = (time.perf_counter() - start) * 1000
                res.text += delta.get("content") or ""
                for tc in delta.get("tool_calls") or []:
                    slot = calls.setdefault(tc.get("index", 0), {"name": "", "arguments": ""})
                    fn = tc.get("function", {})
                    slot["name"] += fn.get("name") or ""
                    slot["arguments"] += fn.get("arguments") or ""
    res.total_ms = (time.perf_counter() - start) * 1000
    res.tool_calls = [calls[i] for i in sorted(calls)]
    return res


def median(values: list[float | None]) -> float | None:
    clean = [v for v in values if v is not None]
    return statistics.median(clean) if clean else None


def fmt(value: float | None, digits: int = 0) -> str:
    return "n/d" if value is None else f"{value:.{digits}f}"


def table(headers: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines)
