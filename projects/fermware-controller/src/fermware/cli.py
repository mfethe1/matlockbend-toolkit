"""Top-level CLI for FermWare Controller.

This project is intentionally small right now (simulator + runtime stubs), but we
still publish console_scripts so the package is runnable immediately after
install.

Keeping this file lightweight avoids "installed but not runnable" surprises.
"""

from __future__ import annotations

import typer

from . import __version__
from .simulator.cli import app as simulator_app

app = typer.Typer(add_completion=False, help="FermWare Controller CLI")

# Nest simulator commands under the main CLI so users can run:
#   fermware sim run ...
app.add_typer(simulator_app, name="sim", help="Fermentation simulator commands")


@app.callback(invoke_without_command=True)
def _callback(
    ctx: typer.Context,
    version: bool = typer.Option(False, "--version", help="Show version and exit"),
):
    """Global options."""
    if version:
        typer.echo(__version__)
        raise typer.Exit(0)

    # If no command was provided, show help (exit code 0).
    if ctx.invoked_subcommand is None:
        typer.echo(ctx.get_help())
        raise typer.Exit(0)


def main() -> None:
    """Console-script entrypoint."""
    app()
