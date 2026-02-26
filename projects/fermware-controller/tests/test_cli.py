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
    # Small/fast run: 0.001h = 3.6s, dt=1s => ceil => 4 steps.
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
    assert payload["steps"] == 4
    assert payload["actual_duration_hours"] >= payload["duration_hours"]
    assert payload["organism"] == "ecoli"
    assert "final" in payload


def test_sim_run_jsonl_path_creates_parent_dirs(tmp_path) -> None:
    out = tmp_path / "nested" / "sim" / "tags.jsonl"
    result = runner.invoke(
        fermware_app,
        [
            "sim",
            "run",
            "--duration-hours",
            "0.001",
            "--dt-seconds",
            "1",
            "--jsonl-path",
            str(out),
            "--seed",
            "123",
        ],
    )
    assert result.exit_code == 0
    assert out.exists()
    assert out.read_text(encoding="utf-8").strip() != ""


def test_sim_run_csv_path_creates_parent_dirs_and_writes_header(tmp_path) -> None:
    out = tmp_path / "nested" / "sim" / "tags.csv"
    result = runner.invoke(
        fermware_app,
        [
            "sim",
            "run",
            "--duration-hours",
            "0.001",
            "--dt-seconds",
            "1",
            "--csv-path",
            str(out),
            "--seed",
            "123",
        ],
    )

    assert result.exit_code == 0
    assert out.exists()

    text = out.read_text(encoding="utf-8").strip().splitlines()
    assert len(text) >= 2  # header + at least 1 row
    assert text[0].startswith("TS.UnixSeconds,PV.pH,PV.DO")
