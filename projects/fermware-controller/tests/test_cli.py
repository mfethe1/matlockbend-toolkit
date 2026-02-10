from __future__ import annotations

from typer.testing import CliRunner

from fermware import __version__
from fermware.cli import app as fermware_app
from fermware.simulator.cli import app as sim_app


runner = CliRunner()


def test_fermware_cli_version_flag_prints_version():
    result = runner.invoke(fermware_app, ["--version"])
    assert result.exit_code == 0
    assert result.stdout.strip() == __version__


def test_simulator_cli_runs_and_prints_summary():
    # This Typer app only has one command, so Typer exposes it as the root command.
    # Invoke without the "run" subcommand name.
    result = runner.invoke(
        sim_app, ["--duration-hours", "0.001", "--dt-seconds", "1", "--seed", "0"]
    )
    assert result.exit_code == 0
    assert "Simulated" in result.stdout


def test_simulator_cli_can_emit_json_summary():
    result = runner.invoke(
        sim_app,
        [
            "--duration-hours",
            "0.001",
            "--dt-seconds",
            "1",
            "--seed",
            "0",
            "--summary-json",
        ],
    )
    assert result.exit_code == 0

    payload = __import__("json").loads(result.stdout)
    assert payload["steps"] > 0
    assert payload["organism"] == "ecoli"
    assert "final" in payload and isinstance(payload["final"], dict)


def test_simulator_is_exposed_under_main_cli():
    result = runner.invoke(
        fermware_app,
        ["sim", "run", "--duration-hours", "0.001", "--dt-seconds", "1", "--seed", "0"],
    )
    assert result.exit_code == 0
    assert "Simulated" in result.stdout


def test_simulator_cli_rejects_unknown_organism():
    result = runner.invoke(
        sim_app,
        ["--duration-hours", "0.001", "--dt-seconds", "1", "--organism", "unknown"],
    )
    assert result.exit_code != 0
    assert "organism must be one of" in result.stdout + result.stderr


def test_simulator_cli_rejects_conflicting_output_flags():
    result = runner.invoke(
        sim_app,
        [
            "--duration-hours",
            "0.001",
            "--dt-seconds",
            "1",
            "--jsonl",
            "--summary-json",
        ],
    )
    assert result.exit_code != 0
    assert "mutually exclusive" in (result.stdout + result.stderr).lower()


def test_simulator_cli_can_write_jsonl_to_file(tmp_path):
    out = tmp_path / "tags.jsonl"
    result = runner.invoke(
        sim_app,
        [
            "--duration-hours",
            "0.001",
            "--dt-seconds",
            "1",
            "--seed",
            "0",
            "--jsonl-path",
            str(out),
        ],
    )
    assert result.exit_code == 0
    assert result.stdout.strip() == ""  # file output should be quiet by default

    lines = out.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) > 0
    payload = __import__("json").loads(lines[-1])
    assert payload["STATUS.Phase"]


def test_simulator_cli_rejects_jsonl_and_jsonl_path_together(tmp_path):
    out = tmp_path / "tags.jsonl"
    result = runner.invoke(
        sim_app,
        [
            "--duration-hours",
            "0.001",
            "--dt-seconds",
            "1",
            "--jsonl",
            "--jsonl-path",
            str(out),
        ],
    )
    assert result.exit_code != 0
    assert "mutually exclusive" in (result.stdout + result.stderr).lower()
