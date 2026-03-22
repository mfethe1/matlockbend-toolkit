#!/usr/bin/env python3
"""
JiraFlow CLI Tool

Command-line interface for local testing and development.

Usage:
    jiraflow config init           # Initialize configuration
    jiraflow config show           # Show current configuration
    jiraflow triage <ticket_id>    # Triage a single ticket
    jiraflow batch triage          # Batch triage backlog
    jiraflow webhook replay <id>   # Replay a webhook
    jiraflow health                # Check API health
"""

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import click
import httpx
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

console = Console()


def get_config_path() -> Path:
    """Get configuration file path."""
    return Path.home() / ".jiraflow" / "config.json"


def load_config() -> dict[str, Any]:
    """Load configuration from file."""
    config_path = get_config_path()
    if config_path.exists():
        return json.loads(config_path.read_text())
    return {}


def save_config(config: dict[str, Any]) -> None:
    """Save configuration to file."""
    config_path = get_config_path()
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(json.dumps(config, indent=2))


def get_client() -> httpx.Client:
    """Get HTTP client with authentication.

    Supports env var overrides (useful in CI and quick one-off checks):
    - JIRAFLOW_API_URL
    - JIRAFLOW_API_KEY
    """

    import os

    config = load_config()

    base_url = os.getenv("JIRAFLOW_API_URL") or config.get("api_url", "http://localhost:8000")
    api_key = os.getenv("JIRAFLOW_API_KEY") or config.get("api_key", "")

    return httpx.Client(
        base_url=base_url,
        headers={"Authorization": f"Bearer {api_key}"},
        timeout=60.0,
    )


@click.group()
@click.version_option(version="1.0.0", prog_name="jiraflow")
def cli():
    """JiraFlow CLI - AI-powered Jira ticket management."""
    pass


# ============================================================================
# Config Commands
# ============================================================================


@cli.group()
def config():
    """Configuration management."""
    pass


@config.command("init")
@click.option("--api-url", prompt="API URL", default="http://localhost:8000")
@click.option("--api-key", prompt="API Key", hide_input=True)
def config_init(api_url: str, api_key: str):
    """Initialize JiraFlow configuration."""
    config_data = {
        "api_url": api_url,
        "api_key": api_key,
        "created_at": datetime.now().isoformat(),
    }
    save_config(config_data)
    console.print("[green]✓[/green] Configuration saved to ~/.jiraflow/config.json")


@config.command("show")
def config_show():
    """Show current configuration."""
    config_data = load_config()
    if not config_data:
        console.print("[yellow]No configuration found. Run 'jiraflow config init' first.[/yellow]")
        return

    table = Table(title="JiraFlow Configuration")
    table.add_column("Setting", style="cyan")
    table.add_column("Value", style="green")

    for key, value in config_data.items():
        if key == "api_key":
            value = value[:8] + "..." if len(value) > 8 else "***"
        table.add_row(key, str(value))

    console.print(table)


@config.command("set")
@click.argument("key")
@click.argument("value")
def config_set(key: str, value: str):
    """Set a configuration value."""
    config_data = load_config()
    config_data[key] = value
    save_config(config_data)
    console.print(f"[green]✓[/green] Set {key}")


# ============================================================================
# Health Commands
# ============================================================================


@cli.command()
def health():
    """Check API health status.

    This is a *remote* health check against the configured JiraFlow API base URL.

    Endpoints checked (unauthenticated):
    - /api/v1/health         (liveness)
    - /api/v1/ready          (dependency readiness)
    - /api/v1/health/worker  (ARQ worker heartbeat)

    Note: /api/v1/status provides richer details but is permission-gated.
    """

    def _color_for_status(value: str) -> str:
        return {
            "healthy": "green",
            "ready": "green",
            "degraded": "yellow",
            "starting": "yellow",
            "unhealthy": "red",
            "not_ready": "red",
            "unknown": "dim",
        }.get(value, "white")

    with get_client() as client:
        try:
            rows: list[tuple[str, str, str]] = []

            # Liveness
            try:
                r = client.get("/api/v1/health")
                data = r.json()
                status_val = data.get("status", "unknown")
                rows.append(("api", status_val, f"version={data.get('version', 'unknown')}"))
            except Exception as e:
                rows.append(("api", "unhealthy", f"error={e}"))

            # Readiness + dependency summary
            try:
                r = client.get("/api/v1/ready")
                data = r.json()
                status_val = data.get("status", "unknown")
                checks = data.get("checks", {}) or {}
                degraded = [k for k, v in checks.items() if v != "healthy"]
                msg = "all dependencies healthy" if not degraded else f"non-healthy: {', '.join(sorted(degraded))}"
                rows.append(("dependencies", status_val, msg))
            except Exception as e:
                rows.append(("dependencies", "unknown", f"error={e}"))

            # Worker heartbeat
            try:
                r = client.get("/api/v1/health/worker")
                data = r.json()
                status_val = data.get("status", "unknown")
                base_msg = data.get("message", "")
                details = data.get("details") or {}

                # Make it ops-friendly: surface the key used + identifying info.
                parts: list[str] = [base_msg] if base_msg else []

                age = details.get("age_seconds")
                if age is not None:
                    parts.append(f"age={age}s")

                ttl = details.get("redis_ttl_seconds")
                if ttl is not None:
                    parts.append(f"ttl={ttl}s")

                max_age = details.get("max_age_seconds")
                if max_age is not None:
                    parts.append(f"max_age={round(float(max_age), 1)}s")

                redis_key = details.get("redis_key")
                if redis_key:
                    parts.append(f"key={redis_key}")

                host = details.get("host")
                pid = details.get("pid")
                queue = details.get("queue")
                env = details.get("env")
                version = details.get("version")
                build_sha = details.get("build_sha")
                ident_bits = [
                    f"host={host}" if host else None,
                    f"pid={pid}" if pid is not None else None,
                    f"queue={queue}" if queue else None,
                    f"env={env}" if env else None,
                    f"version={version}" if version else None,
                    f"sha={str(build_sha)[:8]}" if build_sha else None,
                ]
                ident = ",".join([b for b in ident_bits if b])
                if ident:
                    parts.append(ident)

                msg = " | ".join(parts) if parts else ""
                rows.append(("worker", status_val, msg))
            except Exception as e:
                rows.append(("worker", "unknown", f"error={e}"))

            table = Table(title="JiraFlow Remote Health")
            table.add_column("Component", style="cyan")
            table.add_column("Status")
            table.add_column("Details")

            for comp, value, msg in rows:
                color = _color_for_status(value)
                table.add_row(comp, f"[{color}]{value}[/{color}]", msg)

            console.print(table)

            # Exit non-zero if anything looks bad.
            #
            # Important: the API can be "ready" even when the background worker is
            # degraded. That’s acceptable for serving reads, but *not* acceptable
            # for automation features (core value prop). Treat worker!=healthy as
            # a failing signal so CI/monitors can page on it.
            for comp, value, _ in rows:
                if value in {"unhealthy", "not_ready"}:
                    sys.exit(2)
                if comp == "worker" and value != "healthy":
                    sys.exit(2)

        except httpx.HTTPError as e:
            console.print(f"[red]Error connecting to API: {e}[/red]")
            sys.exit(1)


# ============================================================================
# Triage Commands
# ============================================================================


@cli.group()
def triage():
    """Ticket triage commands."""
    pass


@triage.command("ticket")
@click.argument("ticket_id")
@click.option("--json-output", "-j", is_flag=True, help="Output as JSON")
def triage_ticket(ticket_id: str, json_output: bool):
    """Triage a single ticket."""
    with get_client() as client:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            progress.add_task(description=f"Triaging {ticket_id}...", total=None)

            try:
                response = client.post("/api/v1/triage", json={"ticket_id": ticket_id})
                response.raise_for_status()
                result = response.json()

            except httpx.HTTPError as e:
                console.print(f"[red]Error: {e}[/red]")
                sys.exit(1)

        if json_output:
            console.print_json(data=result)
        else:
            _print_triage_result(result)


def _print_triage_result(result: dict[str, Any]):
    """Print triage result in a nice format."""
    console.print("\n[bold]Triage Result[/bold]")
    console.print(f"Ticket: {result.get('ticket_id', 'N/A')}")

    score = result.get("overall_score", 0)
    score_color = "green" if score >= 0.7 else "yellow" if score >= 0.4 else "red"
    console.print(f"Score: [{score_color}]{score:.2f}[/{score_color}]")

    if complexity := result.get("complexity", {}):
        console.print(f"\n[bold]Complexity:[/bold] {complexity.get('level', 'N/A')}")
        if factors := complexity.get("factors", []):
            for factor in factors:
                console.print(f"  • {factor}")

    if automation := result.get("automation_readiness", {}):
        ready = automation.get("ready", False)
        ready_color = "green" if ready else "red"
        console.print(f"\n[bold]Automation Ready:[/bold] [{ready_color}]{ready}[/{ready_color}]")

    if recommendations := result.get("recommendations", []):
        console.print("\n[bold]Recommendations:[/bold]")
        for rec in recommendations:
            console.print(f"  • {rec}")


@triage.command("batch")
@click.option("--dry-run", is_flag=True, help="Preview without processing")
@click.option("--limit", default=100, help="Maximum tickets to process")
@click.option("--concurrency", default=5, help="Parallel workers")
def triage_batch(dry_run: bool, limit: int, concurrency: int):
    """Batch triage backlog tickets."""
    with get_client() as client:
        console.print("\n[bold]Batch Triage[/bold]")
        console.print(f"Dry run: {dry_run}")
        console.print(f"Limit: {limit}")
        console.print(f"Concurrency: {concurrency}\n")

        try:
            response = client.post(
                "/api/v1/batch/triage",
                json={
                    "dry_run": dry_run,
                    "limit": limit,
                    "concurrency": concurrency,
                },
            )
            response.raise_for_status()
            result = response.json()

            console.print(f"[green]✓[/green] Job started: {result.get('job_id', 'N/A')}")
            console.print(f"Total tickets: {result.get('total_items', 0)}")

        except httpx.HTTPError as e:
            console.print(f"[red]Error: {e}[/red]")
            sys.exit(1)


# ============================================================================
# Webhook Commands
# ============================================================================


@cli.group()
def webhook():
    """Webhook management commands."""
    pass


@webhook.command("list")
@click.option("--status", type=click.Choice(["pending", "delivered", "failed"]))
@click.option("--limit", default=20)
def webhook_list(status: str | None, limit: int):
    """List recent webhooks."""
    with get_client() as client:
        try:
            params = {"limit": limit}
            if status:
                params["status"] = status

            response = client.get("/api/v1/webhooks", params=params)
            response.raise_for_status()
            webhooks = response.json()

            if not webhooks:
                console.print("[yellow]No webhooks found[/yellow]")
                return

            table = Table(title="Recent Webhooks")
            table.add_column("ID", style="dim")
            table.add_column("Source")
            table.add_column("Event")
            table.add_column("Status")
            table.add_column("Received")

            for wh in webhooks:
                status_color = {
                    "delivered": "green",
                    "pending": "yellow",
                    "failed": "red",
                }.get(wh.get("status", ""), "white")

                table.add_row(
                    wh.get("id", "")[:8],
                    wh.get("source", ""),
                    wh.get("event_type", ""),
                    f"[{status_color}]{wh.get('status', '')}[/{status_color}]",
                    wh.get("received_at", "")[:19],
                )

            console.print(table)

        except httpx.HTTPError as e:
            console.print(f"[red]Error: {e}[/red]")
            sys.exit(1)


@webhook.command("replay")
@click.argument("webhook_id")
@click.option("--dry-run", is_flag=True, help="Preview without replaying")
def webhook_replay(webhook_id: str, dry_run: bool):
    """Replay a webhook."""
    with get_client() as client:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            progress.add_task(description=f"Replaying {webhook_id}...", total=None)

            try:
                response = client.post(
                    f"/api/v1/webhooks/{webhook_id}/replay", json={"dry_run": dry_run}
                )
                response.raise_for_status()
                result = response.json()

            except httpx.HTTPError as e:
                console.print(f"[red]Error: {e}[/red]")
                sys.exit(1)

        if result.get("success"):
            console.print("[green]✓[/green] Webhook replayed successfully")
        else:
            console.print(f"[red]✗[/red] Replay failed: {result.get('error', 'Unknown error')}")


@webhook.command("replay-failed")
@click.option("--max-retries", default=3)
def webhook_replay_failed(max_retries: int):
    """Replay all failed webhooks."""
    with get_client() as client:
        try:
            response = client.post(
                "/api/v1/webhooks/replay-failed", json={"max_retries": max_retries}
            )
            response.raise_for_status()
            result = response.json()

            console.print(f"[green]✓[/green] Replayed {result.get('replayed', 0)} webhooks")
            console.print(f"Success: {result.get('success', 0)}")
            console.print(f"Failed: {result.get('failed', 0)}")

        except httpx.HTTPError as e:
            console.print(f"[red]Error: {e}[/red]")
            sys.exit(1)


# ============================================================================
# Agent Commands
# ============================================================================


@cli.group()
def agent():
    """Agent management commands."""
    pass


@agent.command("dispatch")
@click.argument("ticket_id")
@click.option("--force", is_flag=True, help="Force dispatch even if not ready")
def agent_dispatch(ticket_id: str, force: bool):
    """Dispatch an agent for a ticket."""
    with get_client() as client:
        console.print(f"\nDispatching agent for {ticket_id}...")

        try:
            response = client.post(
                "/api/v1/agents/dispatch", json={"ticket_id": ticket_id, "force": force}
            )
            response.raise_for_status()
            result = response.json()

            console.print("[green]✓[/green] Agent dispatched")
            console.print(f"Run ID: {result.get('run_id', 'N/A')}")
            console.print(f"Status: {result.get('status', 'N/A')}")

        except httpx.HTTPError as e:
            console.print(f"[red]Error: {e}[/red]")
            sys.exit(1)


@agent.command("status")
@click.argument("run_id")
def agent_status(run_id: str):
    """Check agent run status."""
    with get_client() as client:
        try:
            response = client.get(f"/api/v1/agents/runs/{run_id}")
            response.raise_for_status()
            result = response.json()

            status = result.get("status", "unknown")
            status_color = {
                "completed": "green",
                "running": "yellow",
                "failed": "red",
            }.get(status, "white")

            console.print("\n[bold]Agent Run Status[/bold]")
            console.print(f"Run ID: {run_id}")
            console.print(f"Status: [{status_color}]{status}[/{status_color}]")
            console.print(f"Ticket: {result.get('ticket_id', 'N/A')}")

            if pr_url := result.get("pr_url"):
                console.print(f"PR: {pr_url}")

            if error := result.get("error"):
                console.print(f"[red]Error: {error}[/red]")

        except httpx.HTTPError as e:
            console.print(f"[red]Error: {e}[/red]")
            sys.exit(1)


# ============================================================================
# Reports Commands
# ============================================================================


@cli.group()
def reports():
    """Report generation commands."""
    pass


@reports.command("generate")
@click.argument("report_type", type=click.Choice(["triage", "agent", "usage", "pr"]))
@click.option(
    "--format", "output_format", type=click.Choice(["text", "json", "html"]), default="text"
)
def reports_generate(report_type: str, output_format: str):
    """Generate a report."""
    with get_client() as client:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            progress.add_task(description=f"Generating {report_type} report...", total=None)

            try:
                response = client.post(
                    "/api/v1/reports/generate",
                    json={"report_type": report_type, "format": output_format},
                )
                response.raise_for_status()
                result = response.json()

            except httpx.HTTPError as e:
                console.print(f"[red]Error: {e}[/red]")
                sys.exit(1)

        if output_format == "json":
            console.print_json(data=result)
        else:
            _print_report(result)


def _print_report(report: dict[str, Any]):
    """Print report in text format."""
    console.print(f"\n[bold]{report.get('report_type', 'Report')}[/bold]")
    console.print(
        f"Period: {report.get('period_start', 'N/A')} to {report.get('period_end', 'N/A')}"
    )

    if summary := report.get("summary", {}):
        console.print("\n[bold]Summary[/bold]")
        for key, value in summary.items():
            label = key.replace("_", " ").title()
            console.print(f"  {label}: {value}")


# ============================================================================
# Main Entry Point
# ============================================================================


def main():
    """Main entry point."""
    cli()


if __name__ == "__main__":
    main()
