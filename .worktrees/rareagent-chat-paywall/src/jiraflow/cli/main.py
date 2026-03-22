"""
JiraFlow CLI main module.
Provides commands for local development, testing, and management.
"""

import asyncio

import typer
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

app = typer.Typer(
    name="jiraflow",
    help="JiraFlow Agent CLI - AI-powered Jira automation",
    add_completion=True,
)

console = Console()


# Sub-command groups
server_app = typer.Typer(help="Server management commands")
db_app = typer.Typer(help="Database management commands")
worker_app = typer.Typer(help="Worker management commands")
triage_app = typer.Typer(help="Triage commands")
config_app = typer.Typer(help="Configuration commands")

app.add_typer(server_app, name="server")
app.add_typer(db_app, name="db")
app.add_typer(worker_app, name="worker")
app.add_typer(triage_app, name="triage")
app.add_typer(config_app, name="config")


@app.command()
def version():
    """Show JiraFlow version information."""
    from jiraflow.core.config import settings

    console.print(
        Panel(
            f"[bold blue]JiraFlow Agent[/bold blue]\n\n"
            f"Version: [green]{settings.app_version}[/green]\n"
            f"Environment: [yellow]{settings.environment}[/yellow]",
            title="Version Info",
        )
    )


@app.command()
def status():
    """Check JiraFlow system status.

    This is a lightweight config sanity check (it does not attempt network calls).
    """
    from jiraflow.core.config import settings

    table = Table(title="System Status")
    table.add_column("Component", style="cyan")
    table.add_column("Status")
    table.add_column("Details")

    # API
    table.add_row("API Server", "[green]✓ Configured[/green]", f"{settings.host}:{settings.port}")

    # Database
    db_url = settings.database.url.get_secret_value() if settings.database.url else ""
    db_details = db_url.split("@", 1)[-1] if "@" in db_url else ("configured" if db_url else "")
    table.add_row("Database", "[green]✓ Configured[/green]", db_details)

    # Redis
    redis_url = settings.redis.url.get_secret_value() if settings.redis.url else ""
    table.add_row("Redis", "[green]✓ Configured[/green]", redis_url)

    # Integrations
    table.add_row(
        "Jira",
        "[green]✓ Configured[/green]" if settings.jira.client_id else "[yellow]⚠ Not configured[/yellow]",
        "",
    )
    table.add_row(
        "GitHub",
        "[green]✓ Configured[/green]" if settings.github.app_id else "[yellow]⚠ Not configured[/yellow]",
        "",
    )

    # AI keys are optional depending on which features you use.
    anthropic_ok = bool(settings.ai.anthropic_api_key)
    openai_ok = bool(settings.ai.openai_api_key)
    if anthropic_ok or openai_ok:
        table.add_row(
            "AI Provider",
            "[green]✓ Configured[/green]",
            ", ".join([p for p, ok in [("anthropic", anthropic_ok), ("openai", openai_ok)] if ok]),
        )
    else:
        table.add_row("AI Provider", "[yellow]⚠ Not configured[/yellow]", "Set AI_ANTHROPIC_API_KEY or AI_OPENAI_API_KEY")

    console.print(table)


# Server commands
@server_app.command("start")
def server_start(
    host: str = typer.Option("0.0.0.0", "--host", "-h", help="Host to bind"),
    port: int = typer.Option(8000, "--port", "-p", help="Port to bind"),
    reload: bool = typer.Option(False, "--reload", "-r", help="Enable auto-reload"),
    workers: int = typer.Option(1, "--workers", "-w", help="Number of workers"),
):
    """Start the API server."""
    import uvicorn

    console.print("[bold green]Starting JiraFlow API server...[/bold green]")
    console.print(f"  Host: {host}")
    console.print(f"  Port: {port}")
    console.print(f"  Reload: {reload}")
    console.print(f"  Workers: {workers}")
    console.print()

    uvicorn.run(
        "jiraflow.api.app:create_app",
        host=host,
        port=port,
        reload=reload,
        workers=workers if not reload else 1,
        factory=True,
    )


@server_app.command("dev")
def server_dev():
    """Start server in development mode with auto-reload."""
    server_start(host="127.0.0.1", port=8000, reload=True, workers=1)


# Database commands
@db_app.command("init")
def db_init():
    """Initialize the database."""
    console.print("[bold]Initializing database...[/bold]")

    async def run():
        from jiraflow.core.database import Base, db

        db.init()
        async with db.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        await db.close()

    asyncio.run(run())
    console.print("[green]✓ Database initialized[/green]")


@db_app.command("migrate")
def db_migrate(
    message: str = typer.Option(..., "--message", "-m", help="Migration message"),
    autogenerate: bool = typer.Option(
        True, "--autogenerate/--no-autogenerate", help="Auto-detect model changes"
    ),
):
    """Create a new database migration."""
    import subprocess
    import sys

    console.print(f"[bold]Creating migration: {message}[/bold]")

    cmd = ["alembic", "revision", "-m", message]
    if autogenerate:
        cmd.append("--autogenerate")

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode == 0:
        console.print("[green]✓ Migration created successfully[/green]")
        if result.stdout:
            console.print(result.stdout)
    else:
        console.print("[red]✗ Migration failed[/red]")
        if result.stderr:
            console.print(f"[red]{result.stderr}[/red]")
        sys.exit(1)


@db_app.command("upgrade")
def db_upgrade(
    revision: str = typer.Argument("head", help="Revision to upgrade to"),
):
    """Apply database migrations."""
    import subprocess
    import sys

    console.print(f"[bold]Upgrading database to: {revision}[/bold]")

    result = subprocess.run(
        ["alembic", "upgrade", revision],
        capture_output=True,
        text=True,
    )

    if result.returncode == 0:
        console.print(f"[green]✓ Database upgraded to {revision}[/green]")
        if result.stdout:
            console.print(result.stdout)
    else:
        console.print("[red]✗ Upgrade failed[/red]")
        if result.stderr:
            console.print(f"[red]{result.stderr}[/red]")
        sys.exit(1)


@db_app.command("downgrade")
def db_downgrade(
    revision: str = typer.Argument(..., help="Revision to downgrade to"),
):
    """Rollback database migrations."""
    import subprocess
    import sys

    console.print(f"[bold]Downgrading database to: {revision}[/bold]")

    result = subprocess.run(
        ["alembic", "downgrade", revision],
        capture_output=True,
        text=True,
    )

    if result.returncode == 0:
        console.print(f"[green]✓ Database downgraded to {revision}[/green]")
        if result.stdout:
            console.print(result.stdout)
    else:
        console.print("[red]✗ Downgrade failed[/red]")
        if result.stderr:
            console.print(f"[red]{result.stderr}[/red]")
        sys.exit(1)


@db_app.command("current")
def db_current():
    """Show current database revision."""
    import subprocess
    import sys

    console.print("[bold]Current database revision:[/bold]")

    result = subprocess.run(
        ["alembic", "current"],
        capture_output=True,
        text=True,
    )

    if result.returncode == 0:
        if result.stdout:
            console.print(result.stdout)
        else:
            console.print("[yellow]No migrations applied yet[/yellow]")
    else:
        console.print("[red]✗ Failed to get current revision[/red]")
        if result.stderr:
            console.print(f"[red]{result.stderr}[/red]")
        sys.exit(1)


@db_app.command("history")
def db_history(
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show verbose output"),
):
    """Show migration history."""
    import subprocess
    import sys

    console.print("[bold]Migration history:[/bold]")

    cmd = ["alembic", "history"]
    if verbose:
        cmd.append("--verbose")

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode == 0:
        if result.stdout:
            console.print(result.stdout)
        else:
            console.print("[yellow]No migrations found[/yellow]")
    else:
        console.print("[red]✗ Failed to get history[/red]")
        if result.stderr:
            console.print(f"[red]{result.stderr}[/red]")
        sys.exit(1)


# Worker commands
@worker_app.command("start")
def worker_start(
    concurrency: int = typer.Option(10, "--concurrency", "-c", help="Max concurrent jobs"),
):
    """Start the background worker."""
    console.print("[bold green]Starting JiraFlow worker...[/bold green]")
    console.print(f"  Concurrency: {concurrency}")

    async def run():
        from arq import run_worker

        from jiraflow.worker.settings import WorkerSettings

        # Allow operators to override concurrency from the CLI without editing code.
        # ARQ reads `max_jobs` off the settings object.
        WorkerSettings.max_jobs = int(concurrency)

        await run_worker(WorkerSettings)

    asyncio.run(run())


@worker_app.command("status")
def worker_status(
    output: str = typer.Option("text", "--output", "-o", help="Output format: text|json"),
    strict: bool = typer.Option(
        False,
        "--strict",
        help="Exit non-zero when the worker heartbeat is missing/stale",
    ),
):
    """Check worker status (reads Redis heartbeat and reports age/ttl)."""

    async def run():
        from jiraflow.core.health import HealthStatus, check_worker

        result = await check_worker()

        if output == "json":
            import json

            console.print(
                json.dumps(
                    {
                        "status": result.status.value,
                        "message": result.message,
                        "latency_ms": result.latency_ms,
                        "details": result.details,
                    },
                    indent=2,
                    sort_keys=True,
                )
            )
        else:
            status_color = {
                HealthStatus.HEALTHY: "green",
                HealthStatus.DEGRADED: "yellow",
                HealthStatus.UNHEALTHY: "red",
            }.get(result.status, "yellow")

            console.print(f"[{status_color}]{result.status.value}[/] - {result.message}")

            details = result.details or {}
            # Print a few high-signal fields if present.
            for key in (
                "age_seconds",
                "redis_ttl_seconds",
                "host",
                "pid",
                "queue",
                "ts",
            ):
                if key in details:
                    console.print(f"  {key}: {details[key]}")

        if strict and result.status != HealthStatus.HEALTHY:
            raise typer.Exit(code=2)

    asyncio.run(run())


# Triage commands
@triage_app.command("analyze")
def triage_analyze(
    ticket_id: str = typer.Argument(..., help="Jira ticket ID (e.g., PROJ-123)"),
    org_id: str = typer.Option(None, "--org", "-o", help="Organization ID"),
    output: str = typer.Option("table", "--output", "-f", help="Output format (table, json)"),
):
    """Analyze a Jira ticket using AI triage."""
    import json as json_module
    from uuid import UUID

    console.print(f"[bold]Analyzing ticket: {ticket_id}[/bold]")

    async def run_triage():
        from jiraflow.core.database import db
        from jiraflow.triage.engine import TicketInput, TriageEngine

        db.init()

        try:
            if org_id:
                organization_id = UUID(org_id)
            else:
                console.print("[yellow]⚠ No organization specified, using demo mode[/yellow]")
                organization_id = UUID("00000000-0000-0000-0000-000000000000")

            project_key = ticket_id.split("-")[0] if "-" in ticket_id else "DEMO"

            ticket_input = TicketInput(
                ticket_id=ticket_id,
                project_key=project_key,
                title=f"Ticket {ticket_id}",
                description="CLI triage analysis - provide actual ticket data via Jira integration",
                issue_type="Task",
            )

            engine = TriageEngine()
            result = await engine.triage(ticket=ticket_input, organization_id=organization_id)

            return result
        finally:
            await db.close()

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Running AI analysis...", total=None)
        result = asyncio.run(run_triage())
        progress.update(task, completed=True)

    if output == "json":
        console.print(
            json_module.dumps(
                {
                    "ticket_id": result.ticket_id,
                    "overall_score": result.overall_score,
                    "recommendation": result.recommendation.value,
                    "confidence": result.confidence,
                    "risk_level": result.risk_level.value,
                    "category": result.analysis.category.value,
                    "complexity": result.analysis.complexity.value,
                    "automation_ready": result.automation_ready,
                    "automation_blockers": result.automation_blockers,
                    "next_steps": result.next_steps,
                    "processing_time_ms": result.processing_time_ms,
                },
                indent=2,
            )
        )
    else:
        table = Table(title=f"Triage Results: {ticket_id}")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="green")
        table.add_column("Details")

        score_color = (
            "green"
            if result.overall_score >= 75
            else "yellow"
            if result.overall_score >= 50
            else "red"
        )
        table.add_row(
            "Overall Score",
            f"[{score_color}]{result.overall_score}[/{score_color}]",
            f"{result.confidence:.0%} confidence",
        )
        table.add_row("Recommendation", result.recommendation.value.upper(), "")
        table.add_row("Category", result.analysis.category.value, "")
        table.add_row("Complexity", result.analysis.complexity.value, "")
        table.add_row("Risk Level", result.risk_level.value, "")

        auto_ready = "✓ Yes" if result.automation_ready else "✗ No"
        blockers = (
            ", ".join(result.automation_blockers[:2]) if result.automation_blockers else "None"
        )
        table.add_row("Automation Ready", auto_ready, blockers)

        table.add_row("Processing Time", f"{result.processing_time_ms}ms", "")

        console.print(table)

        if result.next_steps:
            console.print("\n[bold]Next Steps:[/bold]")
            for i, step in enumerate(result.next_steps[:3], 1):
                console.print(f"  {i}. {step}")


@triage_app.command("batch")
def triage_batch(
    project: str = typer.Argument(..., help="Jira project key"),
    jql: str = typer.Option("", "--jql", "-j", help="Additional JQL filter"),
    limit: int = typer.Option(50, "--limit", "-l", help="Maximum tickets to analyze"),
    output: str = typer.Option("table", "--output", "-f", help="Output format (table, json)"),
    status_filter: str = typer.Option(
        "Open", "--status", "-s", help="Status filter (Open, In Progress, All)"
    ),
):
    """Batch analyze tickets in a project."""
    import json as json_module
    from uuid import UUID

    console.print(f"[bold]Batch analyzing project: {project}[/bold]")

    async def run_batch_triage():
        from jiraflow.core.config import settings
        from jiraflow.core.database import db
        from jiraflow.triage.engine import TicketInput, TriageEngine

        db.init()

        try:
            organization_id = UUID("00000000-0000-0000-0000-000000000000")
            engine = TriageEngine()
            results = []
            tickets: list = []

            # Check if Jira is configured
            jira_configured = bool(settings.jira.client_id)

            if jira_configured:
                # Use Jira API to fetch tickets
                from jiraflow.integrations.jira import JiraClient

                console.print("[dim]Fetching tickets from Jira...[/dim]")
                client = JiraClient()

                # Build JQL query
                base_jql = f"project = {project}"
                if status_filter.lower() != "all":
                    base_jql += f" AND status = '{status_filter}'"
                if jql:
                    base_jql += f" AND ({jql})"
                base_jql += " ORDER BY created DESC"

                try:
                    issues = await client.search_issues(base_jql, max_results=limit)
                    tickets = [
                        TicketInput(
                            ticket_id=issue.key,
                            project_key=project,
                            title=issue.summary,
                            description=issue.description or "",
                            issue_type=issue.issue_type,
                            priority=issue.priority,
                            labels=issue.labels,
                            components=issue.components,
                        )
                        for issue in issues
                    ]
                except Exception as e:
                    console.print(f"[yellow]⚠ Could not fetch from Jira: {e}[/yellow]")
                    console.print("[dim]Using demo tickets instead...[/dim]")
                    jira_configured = False

            if not jira_configured:
                # Generate demo tickets for testing
                console.print("[yellow]⚠ Jira not configured, using demo tickets[/yellow]")
                demo_tickets = [
                    ("Fix null pointer exception in UserService", "Bug", "High"),
                    ("Add pagination to /api/users endpoint", "Story", "Medium"),
                    ("Update README with deployment instructions", "Task", "Low"),
                    ("Refactor authentication module for clarity", "Story", "Medium"),
                    ("Security: Validate user input in login form", "Bug", "Critical"),
                    ("Performance: Optimize database queries", "Story", "High"),
                    ("Add unit tests for PaymentService", "Task", "Medium"),
                    ("Fix CSS layout issue on mobile devices", "Bug", "Medium"),
                    ("Implement rate limiting for API endpoints", "Story", "High"),
                    ("Update dependencies to latest versions", "Task", "Low"),
                ]
                tickets = [
                    TicketInput(
                        ticket_id=f"{project}-{i + 1}",
                        project_key=project,
                        title=title,
                        description=f"Demo ticket for batch analysis: {title}",
                        issue_type=issue_type,
                        priority=priority,
                    )
                    for i, (title, issue_type, priority) in enumerate(demo_tickets[:limit])
                ]

            total = len(tickets)
            console.print(f"[dim]Found {total} tickets to analyze[/dim]\n")

            # Process each ticket with progress
            for i, ticket in enumerate(tickets):
                console.print(f"[dim]Analyzing [{i + 1}/{total}] {ticket.ticket_id}...[/dim]")
                try:
                    result = await engine.triage(ticket=ticket, organization_id=organization_id)
                    results.append(
                        {
                            "ticket_id": result.ticket_id,
                            "title": ticket.title[:50] + "..."
                            if len(ticket.title) > 50
                            else ticket.title,
                            "score": result.overall_score,
                            "recommendation": result.recommendation.value,
                            "category": result.analysis.category.value,
                            "complexity": result.analysis.complexity.value,
                            "risk": result.risk_level.value,
                            "automation_ready": result.automation_ready,
                            "processing_time_ms": result.processing_time_ms,
                        }
                    )
                except Exception as e:
                    console.print(f"[red]  Error analyzing {ticket.ticket_id}: {e}[/red]")
                    results.append(
                        {
                            "ticket_id": ticket.ticket_id,
                            "title": ticket.title[:50],
                            "score": 0,
                            "recommendation": "error",
                            "category": "unknown",
                            "complexity": "unknown",
                            "risk": "unknown",
                            "automation_ready": False,
                            "processing_time_ms": 0,
                            "error": str(e),
                        }
                    )

            return results

        finally:
            await db.close()

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Running batch triage analysis...", total=None)
        results = asyncio.run(run_batch_triage())
        progress.update(task, completed=True)

    if output == "json":
        console.print(json_module.dumps(results, indent=2))
    else:
        # Summary statistics
        total = len(results)
        auto_ready = sum(1 for r in results if r.get("automation_ready"))
        avg_score = sum(r.get("score", 0) for r in results) / total if total > 0 else 0

        console.print(f"\n[bold]Batch Triage Results: {project}[/bold]")
        console.print(f"  Total tickets: {total}")
        console.print(
            f"  Automation ready: [green]{auto_ready}[/green] ({auto_ready * 100 // total if total else 0}%)"
        )
        console.print(f"  Average score: [cyan]{avg_score:.1f}[/cyan]\n")

        # Results table
        table = Table(title=f"Triage Results for {project}")
        table.add_column("Ticket", style="cyan", width=12)
        table.add_column("Title", width=35)
        table.add_column("Score", justify="right", width=6)
        table.add_column("Recommendation", width=12)
        table.add_column("Complexity", width=10)
        table.add_column("Auto", width=5)

        for r in results:
            score = r.get("score", 0)
            score_color = "green" if score >= 75 else "yellow" if score >= 50 else "red"
            auto_symbol = "✓" if r.get("automation_ready") else "✗"
            auto_color = "green" if r.get("automation_ready") else "dim"

            table.add_row(
                r.get("ticket_id", ""),
                r.get("title", "")[:35],
                f"[{score_color}]{score}[/{score_color}]",
                r.get("recommendation", "").upper(),
                r.get("complexity", ""),
                f"[{auto_color}]{auto_symbol}[/{auto_color}]",
            )

        console.print(table)

        # Recommendations summary
        by_recommendation = {}
        for r in results:
            rec = r.get("recommendation", "unknown")
            by_recommendation[rec] = by_recommendation.get(rec, 0) + 1

        console.print("\n[bold]Recommendation Summary:[/bold]")
        for rec, count in sorted(by_recommendation.items(), key=lambda x: -x[1]):
            console.print(f"  {rec.upper()}: {count} tickets")


# Config commands
@config_app.command("show")
def config_show():
    """Show current configuration."""
    from jiraflow.core.config import settings

    table = Table(title="Configuration")
    table.add_column("Setting", style="cyan")
    table.add_column("Value")

    table.add_row("Environment", settings.environment)
    table.add_row("Debug", str(settings.debug))
    table.add_row("Log Level", settings.log_level)
    table.add_row("API Port", str(settings.api.port))
    table.add_row("Database", "[dim]configured[/dim]")
    table.add_row("Redis", settings.redis.url)

    console.print(table)


@config_app.command("validate")
def config_validate():
    """Validate configuration."""
    console.print("[bold]Validating configuration...[/bold]")

    errors = []
    warnings = []

    from jiraflow.core.config import settings

    # Check required settings
    if not settings.secret_key or len(settings.secret_key) < 32:
        errors.append("SECRET_KEY must be at least 32 characters")

    if not settings.database.url:
        errors.append("DATABASE_URL is required")

    if not settings.redis.url:
        errors.append("REDIS_URL is required")

    # Check optional integrations
    if not settings.jira.client_id:
        warnings.append("Jira integration not configured")

    if not settings.github.app_id:
        warnings.append("GitHub integration not configured")

    if not settings.anthropic.api_key:
        warnings.append("Anthropic API key not configured")

    # Display results
    if errors:
        console.print("[red]Errors:[/red]")
        for error in errors:
            console.print(f"  ✗ {error}")

    if warnings:
        console.print("[yellow]Warnings:[/yellow]")
        for warning in warnings:
            console.print(f"  ⚠ {warning}")

    if not errors and not warnings:
        console.print("[green]✓ Configuration is valid[/green]")
    elif not errors:
        console.print("[green]✓ Configuration is valid (with warnings)[/green]")
    else:
        console.print("[red]✗ Configuration has errors[/red]")
        raise typer.Exit(1)


@config_app.command("generate-secret")
def config_generate_secret():
    """Generate a secure secret key."""
    import secrets

    secret = secrets.token_hex(32)
    console.print(f"[green]Generated secret key:[/green]\n{secret}")


@app.command()
def health():
    """Check system health."""

    async def run():
        from jiraflow.core.cache import cache
        from jiraflow.core.database import db
        from jiraflow.core.health import health_checker

        # Initialize connections
        try:
            db.init()
            cache.init()
        except Exception as e:
            console.print(f"[red]Failed to initialize: {e}[/red]")
            return

        health = await health_checker.check_all(use_cache=False)

        # Close connections
        await db.close()
        await cache.close()

        # Display results
        table = Table(title="Health Check Results")
        table.add_column("Component", style="cyan")
        table.add_column("Status")
        table.add_column("Latency")
        table.add_column("Message")

        for check in health.checks:
            status_color = {
                "healthy": "green",
                "degraded": "yellow",
                "unhealthy": "red",
                "unknown": "dim",
            }.get(check.status.value, "white")

            table.add_row(
                check.name,
                f"[{status_color}]{check.status.value}[/{status_color}]",
                f"{check.latency_ms:.1f}ms" if check.latency_ms > 0 else "-",
                check.message[:50] if check.message else "",
            )

        console.print(table)

        overall_color = {
            "healthy": "green",
            "degraded": "yellow",
            "unhealthy": "red",
        }.get(health.status.value, "white")

        console.print(f"\nOverall Status: [{overall_color}]{health.status.value}[/{overall_color}]")

    asyncio.run(run())


def main():
    """Main entry point for the CLI."""
    app()


if __name__ == "__main__":
    main()
