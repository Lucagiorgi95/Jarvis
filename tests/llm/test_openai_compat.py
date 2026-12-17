"""OpenAICompatClient con httpx.MockTransport (nessuna rete) — T-101."""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator, Callable
from typing import Any

import httpx
import pytest

from jarvis.core.config import LLMSection
from jarvis.core.contracts import ChatMessage, StreamDone, TextDelta, ToolCallChunk, ToolSpec
from jarvis.core.errors import ExternalServiceError
from jarvis.llm.openai_compat import OpenAICompatClient

MSGS = [ChatMessage(role="user", content="ciao")]


def sse(*events: dict[str, Any]) -> list[bytes]:
    return [f"data: {json.dumps(e)}\n\n".encode() for e in events] + [b"data: [DONE]\n\n"]


def text_event(text: str) -> dict[str, Any]:
    return {"choices": [{"index": 0, "delta": {"content": text}}]}


class Body(httpx.AsyncByteStream):
    """Corpo SSE con pause opzionali; registra se è stato chiuso."""

    def __init__(self, parts: list[bytes], delay: float = 0.0) -> None:
        self.parts, self.delay, self.closed, self.sent = parts, delay, False, 0

    async def __aiter__(self) -> AsyncIterator[bytes]:
        for part in self.parts:
            if self.delay:
                await asyncio.sleep(self.delay)
            self.sent += 1
            yield part

    async def aclose(self) -> None:
        self.closed = True


def client_for(
    handler: Callable[[httpx.Request], httpx.Response], **cfg: Any
) -> OpenAICompatClient:
    section = LLMSection(base_url="http://llm.test/v1", **cfg)
    return OpenAICompatClient(section, transport=httpx.MockTransport(handler), backoff_s=0.001)


async def collect(client: OpenAICompatClient, **kw: Any) -> list[Any]:
    return [c async for c in client.stream_chat(MSGS, **kw)]


async def test_text_stream_and_request_body() -> None:
    seen: dict[str, Any] = {}

    def handler(req: httpx.Request) -> httpx.Response:
        seen.update(json.loads(req.content))
        usage = {"choices": [], "usage": {"prompt_tokens": 7, "completion_tokens": 2}}
        return httpx.Response(
            200, stream=Body(sse(text_event("Buon"), text_event("giorno"), usage))
        )

    chunks = await collect(client_for(handler, model="m"))
    assert "".join(c.text for c in chunks if isinstance(c, TextDelta)) == "Buongiorno"
    assert chunks[-1] == StreamDone(finish_reason="stop", prompt_tokens=7, completion_tokens=2)
    assert seen["model"] == "m"
    assert seen["stream"] is True
    assert seen["reasoning_effort"] == "none"


async def test_tool_call_split_in_four_chunks() -> None:
    parts = [
        {"index": 0, "id": "call_1", "function": {"name": "set_", "arguments": ""}},
        {"index": 0, "function": {"name": "timer", "arguments": '{"min'}},
        {"index": 0, "function": {"arguments": 'utes": '}},
        {"index": 0, "function": {"arguments": "10}"}},
    ]
    events = [{"choices": [{"index": 0, "delta": {"tool_calls": [p]}}]} for p in parts]
    events.append({"choices": [{"index": 0, "delta": {}, "finish_reason": "tool_calls"}]})

    def handler(req: httpx.Request) -> httpx.Response:
        body = json.loads(req.content)
        assert body["tools"][0]["function"]["name"] == "set_timer"
        return httpx.Response(200, stream=Body(sse(*events)))

    spec = ToolSpec(name="set_timer", description="timer", level=0)
    chunks = await collect(client_for(handler), tools=[spec])
    calls = [c for c in chunks if isinstance(c, ToolCallChunk)]
    assert len(calls) == 1
    assert calls[0].call.tool == "set_timer"
    assert calls[0].call.args == {"minutes": 10}
    assert calls[0].call.call_id == "call_1"
    assert chunks[-1].finish_reason == "tool_calls"


async def test_invalid_tool_arguments_raise() -> None:
    bad = {
        "choices": [
            {
                "delta": {
                    "tool_calls": [
                        {"index": 0, "function": {"name": "x", "arguments": "{non json"}}
                    ]
                }
            }
        ]
    }

    def handler(req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, stream=Body(sse(bad)))

    with pytest.raises(ExternalServiceError, match="non JSON"):
        await collect(client_for(handler))


async def test_first_token_timeout() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, stream=Body(sse(text_event("tardi")), delay=0.5))

    with pytest.raises(ExternalServiceError, match="primo token"):
        await collect(client_for(handler, first_token_timeout_s=0.05))


async def test_http_500_retries_then_fails() -> None:
    calls = 0

    def handler(req: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(500, text="boom")

    with pytest.raises(ExternalServiceError) as err:
        await collect(client_for(handler, max_retries=2))
    assert calls == 3
    assert err.value.recoverable


async def test_http_500_then_success() -> None:
    calls = 0

    def handler(req: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(503)
        return httpx.Response(200, stream=Body(sse(text_event("ok"))))

    chunks = await collect(client_for(handler))
    assert calls == 2
    assert isinstance(chunks[0], TextDelta)


async def test_client_error_is_not_retried() -> None:
    calls = 0

    def handler(req: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(404, text="model not found")

    with pytest.raises(ExternalServiceError, match="404") as err:
        await collect(client_for(handler))
    assert calls == 1
    assert not err.value.recoverable


async def test_cancel_mid_stream_closes_response() -> None:
    body = Body(sse(*[text_event(f"t{i} ") for i in range(50)]), delay=0.01)

    def handler(req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, stream=body)

    stream = client_for(handler).stream_chat(MSGS)
    first = await anext(stream)
    assert isinstance(first, TextDelta)
    await stream.aclose()  # type: ignore[attr-defined]
    assert body.closed
    assert body.sent < 10


async def test_task_cancellation_closes_response() -> None:
    body = Body(sse(*[text_event("x") for i in range(100)]), delay=0.02)

    def handler(req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, stream=body)

    client = client_for(handler)

    async def consume() -> None:
        async for _ in client.stream_chat(MSGS):
            pass

    task = asyncio.create_task(consume())
    await asyncio.sleep(0.08)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert body.closed


def test_count_tokens_estimate() -> None:
    client = client_for(lambda r: httpx.Response(200))
    assert client.count_tokens("") == 0
    assert client.count_tokens("a" * 35) == 10
