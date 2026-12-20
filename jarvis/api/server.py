"""Applicazione FastAPI dell'HUD e server uvicorn nello stesso event loop di Jarvis."""

from __future__ import annotations

import asyncio
import contextlib
import socket
from collections.abc import AsyncIterator, Awaitable, Callable, Iterator
from pathlib import Path
from typing import Any

import structlog
import uvicorn
from fastapi import FastAPI, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from jarvis.api.access import COOKIE, AccessPolicy, is_loopback
from jarvis.api.hub import Hub
from jarvis.api.stats import StatsReader
from jarvis.core.errors import ConfigError

log = structlog.get_logger(__name__)
STATS_EVERY_S = 2.0
NOT_BUILT = (
    "<!doctype html><meta charset=utf-8><title>Jarvis</title><p>L'interfaccia non è ancora "
    "compilata. Nella cartella <code>hud</code>: <code>npm ci</code>, poi "
    "<code>npm run build</code>, e ricarica la pagina."
)
HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; "
        "form-action 'none'; frame-ancestors 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
}


def create_api(
    hub: Hub, policy: AccessPolicy, *, static_dir: Path, stats: StatsReader | None = None
) -> FastAPI:
    @contextlib.asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        hub.start()
        poll = asyncio.create_task(_poll_stats(hub, stats), name="api.stats") if stats else None
        try:
            yield
        finally:
            if poll is not None and stats is not None:
                poll.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await poll
                await stats.aclose()
            await hub.aclose()

    api = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

    @api.middleware("http")
    async def guard(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        token = request.query_params.get("token")
        denied = policy.check(
            client=request.client.host if request.client else "",
            headers=request.headers,
            cookies=request.cookies,
            query_token=token,
        )
        if denied is not None:
            return JSONResponse({"detail": "accesso negato"}, status_code=denied)
        response = await call_next(request)
        response.headers.update(HEADERS)
        if token and policy.token_ok(token):  # dal link col token: poi basta il cookie
            response.set_cookie(COOKIE, token, httponly=True, samesite="strict")
        return response

    @api.get("/api/health")
    async def health() -> dict[str, Any]:
        return {"ok": True, "clients": hub.clients}

    @api.websocket("/ws")
    async def ws(conn: WebSocket) -> None:
        denied = policy.check(
            client=conn.client.host if conn.client else "",
            headers=conn.headers,
            cookies=conn.cookies,
            query_token=conn.query_params.get("token"),
        )
        if denied is not None:
            log.warning("api_ws_denied", status=denied)
            await conn.close(code=1008)
            return
        await conn.accept()
        with contextlib.suppress(WebSocketDisconnect):
            await hub.serve(conn.send_json, conn.receive_json)
        with contextlib.suppress(RuntimeError, WebSocketDisconnect):  # già chiuso dal browser
            await conn.close()

    if (static_dir / "index.html").is_file():
        api.mount("/", StaticFiles(directory=static_dir, html=True), name="hud")
    else:

        @api.get("/")
        async def missing() -> HTMLResponse:
            return HTMLResponse(NOT_BUILT, status_code=503)

    return api


async def _poll_stats(hub: Hub, stats: StatsReader) -> None:
    while True:
        if hub.clients:  # nessuno guarda: nessun lavoro
            try:
                hub.broadcast(await stats.read())
            except Exception as exc:
                log.warning("stats_failed", error=repr(exc))
        await asyncio.sleep(STATS_EVERY_S if hub.clients else 0.5)


class _Server(uvicorn.Server):
    @contextlib.contextmanager
    def capture_signals(self) -> Iterator[None]:
        """Ctrl+C lo gestisce Jarvis, che chiude anche voce e strumenti."""
        yield


class ApiServer:
    """uvicorn nello stesso event loop: `start()` torna quando la porta risponde."""

    def __init__(self, api: FastAPI, *, host: str, port: int, token: str | None = None) -> None:
        if not is_loopback(host) and not token:
            raise ConfigError(
                "per aprire l'API alla rete serve JARVIS__API__TOKEN", key="api.token"
            )
        self._host, self._port = host, port
        self._server = _Server(
            uvicorn.Config(
                api,
                host=host,
                port=port,
                log_config=None,
                access_log=False,
                server_header=False,
                timeout_graceful_shutdown=2,
            )
        )
        self._task: asyncio.Task[None] | None = None

    @property
    def url(self) -> str:
        host = "127.0.0.1" if self._host in ("0.0.0.0", "::") else self._host
        return f"http://{host}:{self._port}"

    async def start(self) -> None:
        with socket.socket() as probe:  # uvicorn, se la porta è occupata, chiude il processo
            try:
                probe.bind((self._host, self._port))
            except OSError as exc:
                error = f"porta {self._port} occupata: Jarvis è già aperto?"
                raise ConfigError(error, key="api.port") from exc
        self._task = asyncio.create_task(self._server.serve(), name="api.server")
        while not self._server.started:
            if self._task.done():
                await self._task
                raise ConfigError(f"API non avviata sulla porta {self._port}", key="api.port")
            await asyncio.sleep(0.02)
        log.info("api_started", url=self.url)

    async def aclose(self) -> None:
        self._server.should_exit = True
        if self._task is not None:
            await self._task
