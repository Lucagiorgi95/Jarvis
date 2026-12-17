"""Client asincrono per server con API compatibile OpenAI (Ollama, llama.cpp, LM Studio, vLLM).

Solo HTTP (httpx), nessun SDK di fornitore. Implementa `LLMClient` di `jarvis.core.contracts`:
streaming SSE, tool call ricomposte, timeout (connessione, primo token, totale), retry solo
prima che lo stream inizi, cancellazione che chiude subito la risposta HTTP.
"""

from __future__ import annotations

import asyncio
import json
import time
from collections.abc import AsyncIterator
from typing import Any

import httpx
import structlog

from jarvis.core.config import LLMSection
from jarvis.core.contracts import (
    ChatMessage,
    LLMChunk,
    StreamDone,
    TextDelta,
    ToolCall,
    ToolCallChunk,
    ToolSpec,
)
from jarvis.core.errors import ExternalServiceError

log = structlog.get_logger(__name__)
SERVICE = "llm"
CHARS_PER_TOKEN = 3.5
_RETRYABLE_STATUS = {408, 429, 500, 502, 503, 504}


class _Retryable(Exception):
    pass


def to_wire(msg: ChatMessage) -> dict[str, Any]:
    """ChatMessage → messaggio dell'API OpenAI."""
    out: dict[str, Any] = {"role": msg.role, "content": msg.content}
    if msg.tool_calls:
        out["tool_calls"] = [
            {
                "id": c.call_id,
                "type": "function",
                "function": {"name": c.tool, "arguments": json.dumps(c.args, ensure_ascii=False)},
            }
            for c in msg.tool_calls
        ]
    if msg.tool_call_id:
        out["tool_call_id"] = msg.tool_call_id
    return out


def tool_to_wire(spec: ToolSpec) -> dict[str, Any]:
    return {
        "type": "function",
        "function": {
            "name": spec.name,
            "description": spec.description,
            "parameters": spec.parameters,
        },
    }


class OpenAICompatClient:
    """`LLMClient` verso `/v1/chat/completions`. Chiudere con `aclose()`."""

    def __init__(
        self,
        cfg: LLMSection,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
        backoff_s: float = 0.5,
    ) -> None:
        self._cfg = cfg
        self._backoff_s = backoff_s
        headers = {"Accept": "text/event-stream"}
        if cfg.api_key is not None:
            headers["Authorization"] = f"Bearer {cfg.api_key.get_secret_value()}"
        self._http = httpx.AsyncClient(
            base_url=cfg.base_url.rstrip("/"),
            headers=headers,
            transport=transport,
            timeout=httpx.Timeout(cfg.timeout_s, connect=cfg.connect_timeout_s),
        )

    async def aclose(self) -> None:
        await self._http.aclose()

    def count_tokens(self, text: str) -> int:
        """Stima prudente (~3,5 caratteri per token in italiano)."""
        return round(len(text) / CHARS_PER_TOKEN) if text else 0

    def _body(
        self,
        messages: list[ChatMessage],
        tools: list[ToolSpec] | None,
        max_tokens: int,
        temperature: float,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {
            "model": self._cfg.model,
            "messages": [to_wire(m) for m in messages],
            "stream": True,
            "stream_options": {"include_usage": True},
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if tools:
            body["tools"] = [tool_to_wire(t) for t in tools]
        if self._cfg.disable_thinking:
            body["reasoning_effort"] = "none"
        return body

    async def _open(self, body: dict[str, Any]) -> httpx.Response:
        """Apre lo stream; ritenta (con backoff) solo errori transitori prima del primo byte."""
        attempts = self._cfg.max_retries + 1
        for attempt in range(attempts):
            try:
                request = self._http.build_request("POST", "/chat/completions", json=body)
                resp = await self._http.send(request, stream=True)
                if resp.status_code in _RETRYABLE_STATUS:
                    await resp.aclose()
                    raise _Retryable(f"HTTP {resp.status_code}")
                if resp.status_code >= 400:
                    detail = (await resp.aread()).decode(errors="replace")[:200]
                    await resp.aclose()
                    raise ExternalServiceError(
                        f"HTTP {resp.status_code}: {detail}", service=SERVICE, recoverable=False
                    )
                return resp
            except (_Retryable, httpx.TransportError) as exc:
                log.warning("llm_retry", attempt=attempt + 1, of=attempts, error=str(exc))
                if attempt + 1 == attempts:
                    raise ExternalServiceError(
                        f"server LLM non disponibile: {exc}", service=SERVICE
                    ) from exc
                await asyncio.sleep(self._backoff_s * 2**attempt)
        raise AssertionError("unreachable")

    async def stream_chat(
        self,
        messages: list[ChatMessage],
        tools: list[ToolSpec] | None = None,
        *,
        max_tokens: int = 512,
        temperature: float = 0.6,
    ) -> AsyncIterator[LLMChunk]:
        start = time.monotonic()
        resp = await self._open(self._body(messages, tools, max_tokens, temperature))
        parser = _StreamParser()
        lines = resp.aiter_lines()
        first_deadline = start + self._cfg.first_token_timeout_s
        total_deadline = start + self._cfg.timeout_s
        try:
            while True:
                deadline = total_deadline if parser.started else min(first_deadline, total_deadline)
                try:
                    line = await asyncio.wait_for(
                        anext(lines), max(0.0, deadline - time.monotonic())
                    )
                except StopAsyncIteration:
                    break
                except TimeoutError:
                    what = "risposta troppo lunga" if parser.started else "nessun primo token"
                    raise ExternalServiceError(f"timeout LLM: {what}", service=SERVICE) from None
                except httpx.TransportError as exc:
                    raise ExternalServiceError(
                        f"stream interrotto: {exc}", service=SERVICE
                    ) from exc
                if parser.feed(line):
                    break
                for chunk in parser.drain():
                    yield chunk
            for chunk in parser.finish():
                yield chunk
            log.debug(
                "llm_done",
                ttft_ms=parser.ttft_ms(start),
                total_ms=round((time.monotonic() - start) * 1000),
                completion_tokens=parser.completion_tokens,
            )
        finally:
            await resp.aclose()  # anche se il consumatore smette di iterare: il server si ferma


class _StreamParser:
    """Accumula gli eventi SSE: testo subito, tool call e usage alla fine."""

    def __init__(self) -> None:
        self.started = False
        self.first_at: float | None = None
        self._ready: list[LLMChunk] = []
        self._calls: dict[int, dict[str, str]] = {}
        self._finish = "stop"
        self.prompt_tokens: int | None = None
        self.completion_tokens: int | None = None

    def feed(self, line: str) -> bool:
        """Elabora una riga SSE; True alla fine dello stream (`[DONE]`)."""
        if not line.startswith("data:"):
            return False
        data = line[5:].strip()
        if data == "[DONE]":
            return True
        event = json.loads(data)
        if usage := event.get("usage"):
            self.prompt_tokens = usage.get("prompt_tokens")
            self.completion_tokens = usage.get("completion_tokens")
        for choice in event.get("choices", []):
            delta = choice.get("delta") or {}
            if text := delta.get("content"):
                self._mark()
                self._ready.append(TextDelta(text=text))
            for tc in delta.get("tool_calls") or []:
                self._mark()
                slot = self._calls.setdefault(
                    tc.get("index", 0), {"id": "", "name": "", "arguments": ""}
                )
                slot["id"] = slot["id"] or tc.get("id") or ""
                fn = tc.get("function") or {}
                slot["name"] += fn.get("name") or ""
                slot["arguments"] += fn.get("arguments") or ""
            if choice.get("finish_reason"):
                self._finish = choice["finish_reason"]
        return False

    def _mark(self) -> None:
        if not self.started:
            self.started = True
            self.first_at = time.monotonic()

    def drain(self) -> list[LLMChunk]:
        out, self._ready = self._ready, []
        return out

    def finish(self) -> list[LLMChunk]:
        out: list[LLMChunk] = self.drain()
        for index in sorted(self._calls):
            slot = self._calls[index]
            try:
                args = json.loads(slot["arguments"] or "{}")
            except json.JSONDecodeError as exc:
                raise ExternalServiceError(
                    f"tool call {slot['name']}: argomenti non JSON", service=SERVICE
                ) from exc
            call_id = slot["id"] or f"call_{index}"
            out.append(ToolCallChunk(call=ToolCall(call_id=call_id, tool=slot["name"], args=args)))
        out.append(
            StreamDone(
                finish_reason=self._finish,
                prompt_tokens=self.prompt_tokens,
                completion_tokens=self.completion_tokens,
            )
        )
        return out

    def ttft_ms(self, start: float) -> int | None:
        return None if self.first_at is None else round((self.first_at - start) * 1000)
