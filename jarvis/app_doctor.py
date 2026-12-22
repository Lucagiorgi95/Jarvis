"""`jarvis doctor`: controlli indipendenti dell'ambiente, con suggerimento di correzione.

Ogni controllo è una funzione `async (cfg) -> CheckResult`; girano in parallelo con un
timeout complessivo, così il comando risponde in pochi secondi anche se un servizio è giù.
"""

from __future__ import annotations

import asyncio
import importlib.util
import shutil
import socket
import sys
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from typing import Literal

import httpx

from jarvis.core.config import JarvisConfig, load
from jarvis.core.errors import ConfigError

Status = Literal["ok", "warn", "fail"]
ICONS: dict[Status, str] = {"ok": "✅", "warn": "⚠️", "fail": "❌"}
MIN_FREE_GB = 2.0
TTS_FILES = {
    "kokoro": ("kokoro/kokoro-v1.0.onnx", "kokoro/voices-v1.0.bin"),
    "pocket": ("pocket/model.safetensors", "pocket/tokenizer.json", "pocket/{voice}.safetensors"),
}


@dataclass(frozen=True)
class CheckResult:
    name: str
    status: Status
    detail: str
    fix: str = ""


Check = Callable[[JarvisConfig], Awaitable[CheckResult]]


def _server_root(cfg: JarvisConfig) -> str:
    return cfg.llm.base_url.removesuffix("/").removesuffix("/v1")


async def check_python(cfg: JarvisConfig) -> CheckResult:
    ver = ".".join(map(str, sys.version_info[:3]))
    ok = sys.version_info >= (3, 12)
    return CheckResult("Python", "ok" if ok else "fail", ver, "" if ok else "serve Python ≥ 3.12")


async def check_llm_model(cfg: JarvisConfig) -> CheckResult:
    name = "Server LLM e modello"
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(3, connect=2)) as client:
            resp = await client.get(f"{cfg.llm.base_url.rstrip('/')}/models")
            resp.raise_for_status()
            models = {m.get("id", "") for m in resp.json().get("data", [])}
    except (httpx.HTTPError, ValueError) as exc:
        return CheckResult(
            name,
            "fail",
            f"{cfg.llm.base_url} non risponde ({type(exc).__name__})",
            "avvia Ollama (app o `ollama serve`)",
        )
    if cfg.llm.model in models or f"{cfg.llm.model}:latest" in models:
        return CheckResult(name, "ok", cfg.llm.model)
    return CheckResult(
        name, "fail", f"modello {cfg.llm.model} assente", "uv run python scripts/setup_models.py"
    )


async def check_context(cfg: JarvisConfig) -> CheckResult:
    name = "Finestra di contesto"
    want = cfg.runtime_context.total_tokens
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(3, connect=2)) as client:
            resp = await client.post(f"{_server_root(cfg)}/api/show", json={"model": cfg.llm.model})
            resp.raise_for_status()
            params = resp.json().get("parameters", "")
    except (httpx.HTTPError, ValueError):
        return CheckResult(
            name,
            "warn",
            "non verificabile (server non Ollama o giù)",
            "imposta il contesto del server ≥ runtime_context.total_tokens",
        )
    for line in params.splitlines():
        if line.split()[:1] == ["num_ctx"]:
            ctx = int(line.split()[1])
            if ctx >= want:
                return CheckResult(name, "ok", f"num_ctx {ctx} ≥ {want}")
            return CheckResult(
                name, "fail", f"num_ctx {ctx} < {want}", "ricrea l'alias: scripts/setup_models.py"
            )
    return CheckResult(
        name,
        "fail",
        "num_ctx non impostato (default del server)",
        "usa l'alias di config/ollama/*.Modelfile (ADR-004)",
    )


async def check_gpu(cfg: JarvisConfig) -> CheckResult:
    name = "GPU per l'LLM"
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(3, connect=2)) as client:
            resp = await client.get(f"{_server_root(cfg)}/api/ps")
            resp.raise_for_status()
            running = resp.json().get("models", [])
    except (httpx.HTTPError, ValueError):
        return CheckResult(name, "warn", "non verificabile")
    for m in running:
        if m.get("name", "").startswith(cfg.llm.model):
            vram, size = m.get("size_vram", 0), m.get("size", 1)
            pct = round(100 * vram / size) if size else 0
            status: Status = "ok" if pct >= 90 else "warn"
            return CheckResult(
                name,
                status,
                f"{pct}% in VRAM",
                "" if status == "ok" else "libera VRAM (chiudi altri modelli)",
            )
    return CheckResult(name, "warn", "modello non ancora caricato", "verrà caricato al primo uso")


async def check_audio(cfg: JarvisConfig) -> CheckResult:
    name = "Dispositivi audio"
    if not cfg.voice.enabled:
        return CheckResult(name, "ok", "voce disattivata in config")
    if importlib.util.find_spec("sounddevice") is None:
        return CheckResult(name, "fail", "extra voice non installato", "uv sync --extra voice")
    import sounddevice as sd  # noqa: PLC0415  (extra opzionale)

    try:
        mic = sd.query_devices(cfg.voice.input_device, kind="input")["name"]
        out = sd.query_devices(cfg.voice.output_device, kind="output")["name"]
    except (ValueError, sd.PortAudioError) as exc:
        return CheckResult(name, "fail", str(exc), "controlla voice.input_device/output_device")
    return CheckResult(name, "ok", f"in: {mic} · out: {out}")


async def check_voice_models(cfg: JarvisConfig) -> CheckResult:
    name = "Modelli voce"
    if not cfg.voice.enabled:
        return CheckResult(name, "ok", "voce disattivata in config")
    root = cfg.app.models_dir
    tts = cfg.voice.tts
    files = [f.format(voice=tts.voice) for f in TTS_FILES[tts.engine]]
    missing = [f for f in files if not (root / f).exists()]
    if not any((root / "hf").glob("hub/models--*parakeet*")):
        missing.append("parakeet (cache HF)")
    if missing:
        return CheckResult(
            name, "fail", "mancano: " + ", ".join(missing), "uv run python scripts/setup_models.py"
        )
    return CheckResult(name, "ok", f"{tts.engine} ({tts.voice}) + Parakeet presenti")


async def check_disk(cfg: JarvisConfig) -> CheckResult:
    target = cfg.app.data_dir if cfg.app.data_dir.exists() else cfg.app.data_dir.resolve().anchor
    free_gb = shutil.disk_usage(target).free / 1e9
    ok = free_gb >= MIN_FREE_GB
    return CheckResult(
        "Spazio su disco",
        "ok" if ok else "warn",
        f"{free_gb:.0f} GB liberi",
        "" if ok else "libera spazio per dati e log",
    )


async def check_api_port(cfg: JarvisConfig) -> CheckResult:
    name = "Porta API"
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        try:
            sock.bind((cfg.api.host, cfg.api.port))
        except OSError:
            return CheckResult(
                name,
                "warn",
                f"{cfg.api.host}:{cfg.api.port} occupata",
                "Jarvis è già avviato? Oppure cambia api.port",
            )
    return CheckResult(name, "ok", f"{cfg.api.host}:{cfg.api.port} libera")


CHECKS: tuple[Check, ...] = (
    check_python,
    check_llm_model,
    check_context,
    check_gpu,
    check_audio,
    check_voice_models,
    check_disk,
    check_api_port,
)


async def _guarded(check: Check, cfg: JarvisConfig, timeout_s: float) -> CheckResult:
    name = check.__name__.removeprefix("check_")
    try:
        return await asyncio.wait_for(check(cfg), timeout_s)
    except TimeoutError:
        return CheckResult(name, "fail", f"nessuna risposta in {timeout_s:.0f} s")
    except Exception as exc:  # un controllo rotto non deve fermare gli altri
        return CheckResult(name, "fail", f"errore inatteso: {exc!r}")


async def run_checks(
    cfg: JarvisConfig, checks: Sequence[Check] = CHECKS, timeout_s: float = 8.0
) -> list[CheckResult]:
    """Esegue i controlli in parallelo; ognuno ha il suo timeout."""
    return list(await asyncio.gather(*(_guarded(c, cfg, timeout_s) for c in checks)))


def render(results: Sequence[CheckResult]) -> str:
    width = max(len(r.name) for r in results)
    lines = []
    for r in results:
        line = f"{ICONS[r.status]} {r.name:<{width}}  {r.detail}"
        lines.append(line + (f"\n   → {r.fix}" if r.fix and r.status != "ok" else ""))
    return "\n".join(lines)


def exit_code(results: Sequence[CheckResult]) -> int:
    return 1 if any(r.status == "fail" for r in results) else 0


def doctor() -> tuple[str, int]:
    """Carica la config ed esegue tutti i controlli; restituisce (testo, exit code)."""
    try:
        cfg = load()
    except ConfigError as exc:
        return f"{ICONS['fail']} Configurazione  {exc}", 1
    results = [CheckResult("Configurazione", "ok", "valida"), *asyncio.run(run_checks(cfg))]
    return render(results), exit_code(results)
