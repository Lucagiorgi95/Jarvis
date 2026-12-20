"""Riga di comando `jarvis`."""

from __future__ import annotations

import io
import sys

import typer

from jarvis import __version__

app = typer.Typer(help="J.A.R.V.I.S. Local", no_args_is_help=True, add_completion=False)


@app.callback()
def _root() -> None:
    """J.A.R.V.I.S. Local: assistente personale vocale in italiano."""


@app.command()
def version() -> None:
    """Stampa la versione installata."""
    typer.echo(f"jarvis {__version__}")


@app.command()
def doctor() -> None:
    """Verifica l'ambiente (server LLM, modelli, audio, disco, porta)."""
    from jarvis.app_doctor import doctor as run_doctor  # noqa: PLC0415  (avvio rapido della CLI)

    text, code = run_doctor()
    typer.echo(text)
    raise typer.Exit(code)


@app.command()
def chat(
    fake: bool = typer.Option(False, "--fake", help="LLM finto: nessun server richiesto"),
) -> None:
    """Chat da terminale con Jarvis (Ctrl+C annulla la risposta, /esci per uscire)."""
    from jarvis.chat import run_chat  # noqa: PLC0415
    from jarvis.core.config import load  # noqa: PLC0415
    from jarvis.core.logging import configure_logging  # noqa: PLC0415

    cfg = load()
    configure_logging(
        cfg.app.log_level,
        module_levels=cfg.app.log_levels,
        log_file=cfg.app.log_file,
        console=False,
    )  # i log non sporcano la chat
    run_chat(cfg, fake=fake)


@app.command()
def run(
    fake: bool = typer.Option(False, "--fake", help="LLM finto"),
    voice: bool | None = typer.Option(None, "--voice/--text", help="voce o chat (default: config)"),
) -> None:
    """Avvia Jarvis: a voce se `voice.enabled` (o `--voice`), altrimenti la chat testuale."""
    from jarvis.core.config import load  # noqa: PLC0415
    from jarvis.core.logging import configure_logging  # noqa: PLC0415

    cfg = load()
    if not (cfg.voice.enabled if voice is None else voice):
        chat(fake=fake)
        return
    from jarvis.live import run_live  # noqa: PLC0415  (import pesante: solo se serve)

    configure_logging(
        cfg.app.log_level,
        module_levels=cfg.app.log_levels,
        log_file=cfg.app.log_file,
        console=False,
    )
    run_live(cfg, fake_llm=fake)


@app.command()
def hud(
    fake: bool = typer.Option(False, "--fake", help="LLM finto"),
    voice: bool | None = typer.Option(
        None, "--voice/--text", help="con o senza voce (default: config)"
    ),
    browser: bool = typer.Option(True, "--browser/--no-browser", help="apre la pagina"),
) -> None:
    """Avvia Jarvis con l'interfaccia nel browser (http://127.0.0.1:8765)."""
    from jarvis.core.config import load  # noqa: PLC0415
    from jarvis.core.logging import configure_logging  # noqa: PLC0415
    from jarvis.hud_app import run_hud  # noqa: PLC0415

    cfg = load()
    configure_logging(
        cfg.app.log_level,
        module_levels=cfg.app.log_levels,
        log_file=cfg.app.log_file,
        console=False,
    )
    use_voice = cfg.voice.enabled if voice is None else voice
    raise typer.Exit(run_hud(cfg, voice=use_voice, fake_llm=fake, open_browser=browser))


def main() -> None:
    """Punto di ingresso dello script `jarvis`."""
    for stream in (sys.stdout, sys.stderr):  # console Windows cp1252: niente emoji senza UTF-8
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8", errors="replace")
    app()
