"""Riga di comando `jarvis`."""

from __future__ import annotations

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


def main() -> None:
    """Punto di ingresso dello script `jarvis`."""
    app()
