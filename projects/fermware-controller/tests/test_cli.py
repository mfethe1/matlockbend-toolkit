from __future__ import annotations

import json

from typer.testing import CliRunner

from fermware import __version__
from fermware.cli import app as fermware_app


runner = CliRunner()


def test_fermware_no_args_shows_help() -> None:
    result = runner.invoke(fermware_app, [])
    assert result.exit_code == 0
    # Typer help output contains the app name and our nested command group.
    assert "FermWare Controller CLI" in result.stdout
    assert "sim" in result.stdout


def test_fermware_version() -> None:
    result = runner.invoke(fermware_app, ["--version"])
    assert result.exit_code == 0
    assert result.stdout.strip() == __version__


def test_sim_run_summary_json_is_valid() -> None:
    # Small/fast run: 0.001h = 3.6s, dt=1s => 3 steps.
    result = runner.invoke(
        fermware_app,
        [
            "sim",
            "run",
            "--duration-hours",
            "0.001",
            "--dt-seconds",
            "1",
            "--summary-json",
            "--seed",
            "123",
        ],
    )
    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["steps"] == 3
    assert payload["organism"] == "ecoli"
    assert "final" in payload
