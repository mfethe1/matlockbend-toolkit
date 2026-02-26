"""Simulator CLI.

Provides a simple way to generate realistic process-tag streams for demos and
testing.
"""

from __future__ import annotations

import json
from pathlib import Path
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
    jsonl_path: Optional[str] = typer.Option(
        None,
        help="Write JSONL of OPC-like tags to this file (mutually exclusive with --jsonl)",
    ),
    csv_path: Optional[str] = typer.Option(
        None,
        help="Write a CSV tag stream to this file (mutually exclusive with JSONL/--summary-json)",
    ),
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
    if jsonl and jsonl_path:
        raise typer.BadParameter("--jsonl and --jsonl-path are mutually exclusive")

    if csv_path and (jsonl or jsonl_path):
        raise typer.BadParameter(
            "--csv-path is mutually exclusive with JSONL output (--jsonl/--jsonl-path)"
        )

    if csv_path and summary_json:
        raise typer.BadParameter("--csv-path is mutually exclusive with --summary-json")

    if (jsonl or jsonl_path) and summary_json:
        raise typer.BadParameter(
            "--summary-json is mutually exclusive with JSONL output (--jsonl/--jsonl-path)"
        )

    rng = None
    if seed is not None:
        import random

        rng = random.Random(seed)

    sim = BioreactorSimulator(kinetics=kinetics, dt_seconds=dt_seconds, rng=rng)

    import math

    # Use ceil so we simulate *at least* the requested duration.
    steps = max(1, math.ceil(duration_hours * 3600 / dt_seconds))
    last = None

    out_fh = None
    csv_fh = None
    csv_writer = None
    csv_columns = [
        "TS.UnixSeconds",
        "PV.pH",
        "PV.DO",
        "PV.Temperature",
        "PV.Agitation",
        "PV.Airflow",
        "CALC.Biomass",
        "CALC.Substrate",
        "CALC.OUR",
        "CALC.CER",
        "CALC.RQ",
        "STATUS.Phase",
    ]

    try:
        if jsonl_path:
            out_path = Path(jsonl_path)
            # Convenience for demos/CI: create parent directories if missing.
            if out_path.parent != Path("."):
                out_path.parent.mkdir(parents=True, exist_ok=True)
            out_fh = open(out_path, "w", encoding="utf-8")

        if csv_path:
            import csv

            csv_out = Path(csv_path)
            if csv_out.parent != Path("."):
                csv_out.parent.mkdir(parents=True, exist_ok=True)
            csv_fh = open(csv_out, "w", encoding="utf-8", newline="")
            csv_writer = csv.DictWriter(csv_fh, fieldnames=csv_columns)
            csv_writer.writeheader()

        for _ in range(steps):
            sim.step()
            last = sim.get_opc_tags()

            if jsonl:
                typer.echo(json.dumps(last))
            elif out_fh is not None:
                out_fh.write(json.dumps(last) + "\n")
            elif csv_writer is not None:
                # Write a stable, spreadsheet-friendly subset of tags.
                row = {k: last.get(k, "") for k in csv_columns}
                csv_writer.writerow(row)

    finally:
        if out_fh is not None:
            out_fh.close()
        if csv_fh is not None:
            csv_fh.close()

    if summary_json:
        typer.echo(
            json.dumps(
                {
                    "steps": steps,
                    "duration_hours": duration_hours,
                    "actual_duration_hours": steps * dt_seconds / 3600,
                    "dt_seconds": dt_seconds,
                    "organism": org,
                    "final": last,
                }
            )
        )
        return

    if not jsonl and not jsonl_path:
        typer.echo(
            f"Simulated {steps} steps (~{steps * dt_seconds / 3600:g}h; requested {duration_hours:g}h @ {dt_seconds:g}s). "
            f"Final phase={last['STATUS.Phase'] if last else 'n/a'}, "
            f"biomass={last['CALC.Biomass'] if last else 'n/a'}"
        )


def main() -> None:
    """Console-script entrypoint."""
    app()
