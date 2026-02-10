"""Simulator CLI.

Provides a simple way to generate realistic process-tag streams for demos and
testing.
"""

from __future__ import annotations

import json
from typing import Optional

import typer

from .bioreactor import BioreactorSimulator
from .kinetics import CHO, EColi

app = typer.Typer(add_completion=False, help="FermWare simulator")


@app.command("run")
def run(
    duration_hours: float = typer.Option(2.0, min=0.001, help="Simulation duration in hours"),
    dt_seconds: float = typer.Option(10.0, min=0.1, help="Time step in seconds"),
    organism: str = typer.Option("ecoli", help="Kinetics model: ecoli|cho"),
    jsonl: bool = typer.Option(False, help="Emit JSONL of OPC-like tags to stdout"),
    summary_json: bool = typer.Option(
        False,
        help="Emit one JSON summary object (steps/duration/final tags) to stdout",
    ),
    seed: Optional[int] = typer.Option(None, help="RNG seed for reproducible outputs"),
):
    """Run a fermentation simulation."""
    org = organism.lower().strip()
    if org == "ecoli":
        kinetics = EColi()
    elif org == "cho":
        kinetics = CHO()
    else:
        raise typer.BadParameter("organism must be one of: ecoli, cho")
    if jsonl and summary_json:
        raise typer.BadParameter("--jsonl and --summary-json are mutually exclusive")

    rng = None
    if seed is not None:
        import random

        rng = random.Random(seed)

    sim = BioreactorSimulator(kinetics=kinetics, dt_seconds=dt_seconds, rng=rng)

    steps = int(duration_hours * 3600 / dt_seconds)
    last = None
    for _ in range(steps):
        sim.step()
        last = sim.get_opc_tags()
        if jsonl:
            typer.echo(json.dumps(last))

    if summary_json:
        typer.echo(
            json.dumps(
                {
                    "steps": steps,
                    "duration_hours": duration_hours,
                    "dt_seconds": dt_seconds,
                    "organism": org,
                    "final": last,
                }
            )
        )
        return

    if not jsonl:
        typer.echo(
            f"Simulated {steps} steps ({duration_hours:g}h @ {dt_seconds:g}s). "
            f"Final phase={last['STATUS.Phase'] if last else 'n/a'}, "
            f"biomass={last['CALC.Biomass'] if last else 'n/a'}"
        )


def main() -> None:
    """Console-script entrypoint."""
    app()
