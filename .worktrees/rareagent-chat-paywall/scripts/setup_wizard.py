#!/usr/bin/env python3
"""
JiraFlow Setup Wizard

Interactive Python-based setup wizard for cross-platform compatibility.
Usage: python scripts/setup_wizard.py
"""

import os
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

# Rich is optional but provides better UX
try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.prompt import Confirm, Prompt
    from rich.table import Table
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False


class SetupWizard:
    """Interactive setup wizard for JiraFlow."""

    def __init__(self):
        self.config = {}
        self.project_root = Path(__file__).parent.parent
        
        if RICH_AVAILABLE:
            self.console = Console()
        else:
            self.console = None

    def print(self, message: str, style: str = ""):
        """Print a message."""
        if self.console:
            self.console.print(message, style=style)
        else:
            print(message)

    def print_banner(self):
        """Print the JiraFlow banner."""
        banner = """
    ╔═══════════════════════════════════════════════════════════════╗
    ║                                                               ║
    ║                     J I R A F L O W                           ║
    ║                                                               ║
    ║              AI-Powered Jira Automation                       ║
    ║                                                               ║
    ╚═══════════════════════════════════════════════════════════════╝
    """
        if self.console:
            self.console.print(Panel(
                "[bold cyan]JiraFlow[/bold cyan]\n\nAI-Powered Jira Automation",
                title="Welcome",
                border_style="cyan",
            ))
        else:
            print(banner)

    def prompt(self, message: str, default: str = "", password: bool = False) -> str:
        """Prompt for input."""
        if self.console:
            return Prompt.ask(
                message,
                default=default or None,
                password=password,
            ) or default
        else:
            if password:
                import getpass
                return getpass.getpass(f"{message}: ") or default
            else:
                prompt_text = f"{message} [{default}]: " if default else f"{message}: "
                return input(prompt_text) or default

    def confirm(self, message: str, default: bool = True) -> bool:
        """Prompt for yes/no confirmation."""
        if self.console:
            return Confirm.ask(message, default=default)
        else:
            response = input(f"{message} [{'Y/n' if default else 'y/N'}]: ").strip().lower()
            if not response:
                return default
            return response in ("y", "yes")

    def check_prerequisites(self) -> bool:
        """Check required prerequisites."""
        self.print("\n[bold]Checking prerequisites...[/bold]\n")
        
        checks = {
            "docker": shutil.which("docker"),
            "docker-compose": shutil.which("docker-compose") or self._check_docker_compose_plugin(),
            "python": sys.executable,
        }
        
        all_ok = True
        for name, path in checks.items():
            if path:
                self.print(f"  ✓ {name} found", style="green")
            else:
                self.print(f"  ✗ {name} not found", style="red")
                if name in ("docker", "docker-compose"):
                    all_ok = False
        
        return all_ok

    def _check_docker_compose_plugin(self) -> bool:
        """Check if docker compose (v2) is available as plugin."""
        try:
            result = subprocess.run(
                ["docker", "compose", "version"],
                capture_output=True,
                text=True,
            )
            return result.returncode == 0
        except Exception:
            return False

    def select_mode(self) -> str:
        """Select setup mode."""
        self.print("\n[bold]Select setup mode:[/bold]\n")
        self.print("  1) [green]Quick Start[/green] - Minimal config, demo data")
        self.print("  2) [yellow]Standard[/yellow]   - Full config, production-ready")
        self.print("  3) [cyan]Demo Mode[/cyan]  - Preconfigured demo environment")
        self.print("")
        
        choice = self.prompt("Enter choice [1-3]", default="1")
        
        modes = {"1": "quick", "2": "standard", "3": "demo"}
        return modes.get(choice, "quick")

    def collect_jira_config(self):
        """Collect Jira configuration."""
        self.print("\n[bold cyan]Jira Configuration[/bold cyan]\n")
        
        self.config["JIRA_URL"] = self.prompt(
            "Jira Cloud URL (e.g., https://company.atlassian.net)"
        )
        self.config["JIRA_EMAIL"] = self.prompt("Jira admin email")
        self.config["JIRA_API_TOKEN"] = self.prompt(
            "Jira API token (from id.atlassian.com)",
            password=True,
        )

    def collect_github_config(self):
        """Collect GitHub configuration."""
        self.print("\n[bold cyan]GitHub Configuration[/bold cyan]\n")
        
        if self.confirm("Configure GitHub integration?"):
            self.config["GITHUB_APP_ID"] = self.prompt("GitHub App ID")
            self.config["GITHUB_PRIVATE_KEY_PATH"] = self.prompt(
                "Path to GitHub App private key",
                default="./github-app.pem",
            )
            self.config["GITHUB_WEBHOOK_SECRET"] = self.prompt(
                "GitHub webhook secret",
                default=secrets.token_urlsafe(24),
            )

    def collect_ai_config(self):
        """Collect AI configuration."""
        self.print("\n[bold cyan]AI Configuration[/bold cyan]\n")
        self.print("  1) OpenAI (GPT-4)")
        self.print("  2) Anthropic (Claude)")
        self.print("  3) Azure OpenAI")
        self.print("")
        
        choice = self.prompt("Select AI provider [1-3]", default="1")
        
        if choice == "1":
            self.config["AI_PROVIDER"] = "openai"
            self.config["AI_MODEL"] = "gpt-4-turbo-preview"
            self.config["OPENAI_API_KEY"] = self.prompt("OpenAI API key", password=True)
        elif choice == "2":
            self.config["AI_PROVIDER"] = "anthropic"
            self.config["AI_MODEL"] = "claude-3-opus-20240229"
            self.config["ANTHROPIC_API_KEY"] = self.prompt("Anthropic API key", password=True)
        elif choice == "3":
            self.config["AI_PROVIDER"] = "azure"
            self.config["AI_MODEL"] = "gpt-4"
            self.config["AZURE_OPENAI_KEY"] = self.prompt("Azure OpenAI API key", password=True)
            self.config["AZURE_OPENAI_ENDPOINT"] = self.prompt("Azure OpenAI endpoint")
        else:
            self.config["AI_PROVIDER"] = "openai"
            self.config["AI_MODEL"] = "gpt-4-turbo-preview"
            self.config["OPENAI_API_KEY"] = self.prompt("OpenAI API key", password=True)

    def collect_stripe_config(self):
        """Collect Stripe configuration."""
        self.print("\n[bold cyan]Stripe Configuration (Optional)[/bold cyan]\n")
        
        if self.confirm("Configure Stripe for billing?", default=False):
            self.config["STRIPE_SECRET_KEY"] = self.prompt(
                "Stripe secret key (sk_...)",
                password=True,
            )
            self.config["STRIPE_WEBHOOK_SECRET"] = self.prompt(
                "Stripe webhook secret (whsec_...)",
                password=True,
            )
            self.config["STRIPE_PUBLISHABLE_KEY"] = self.prompt(
                "Stripe publishable key (pk_...)"
            )

    def generate_env_file(self):
        """Generate .env file."""
        env_path = self.project_root / ".env"
        
        self.print(f"\n[bold]Generating {env_path}...[/bold]")
        
        # Core settings
        lines = [
            "# JiraFlow Environment Configuration",
            f"# Generated by setup_wizard.py",
            "",
            "# =============================================================================",
            "# CORE SETTINGS",
            "# =============================================================================",
            "",
            "APP_ENV=production",
            "APP_DEBUG=false",
            f"APP_SECRET_KEY={secrets.token_urlsafe(32)}",
            "APP_URL=http://localhost:8000",
            "",
            "DATABASE_URL=postgresql://jiraflow:jiraflow@db:5432/jiraflow",
            "REDIS_URL=redis://redis:6379/0",
            "",
        ]
        
        # Jira config
        if "JIRA_URL" in self.config:
            lines.extend([
                "# =============================================================================",
                "# JIRA CONFIGURATION",
                "# =============================================================================",
                "",
                f"JIRA_URL={self.config.get('JIRA_URL', '')}",
                f"JIRA_EMAIL={self.config.get('JIRA_EMAIL', '')}",
                f"JIRA_API_TOKEN={self.config.get('JIRA_API_TOKEN', '')}",
                "",
            ])
        
        # GitHub config
        if "GITHUB_APP_ID" in self.config:
            lines.extend([
                "# =============================================================================",
                "# GITHUB CONFIGURATION",
                "# =============================================================================",
                "",
                f"GITHUB_APP_ID={self.config.get('GITHUB_APP_ID', '')}",
                f"GITHUB_PRIVATE_KEY_PATH={self.config.get('GITHUB_PRIVATE_KEY_PATH', '')}",
                f"GITHUB_WEBHOOK_SECRET={self.config.get('GITHUB_WEBHOOK_SECRET', '')}",
                "",
            ])
        
        # AI config
        if "AI_PROVIDER" in self.config:
            lines.extend([
                "# =============================================================================",
                "# AI CONFIGURATION",
                "# =============================================================================",
                "",
                f"AI_PROVIDER={self.config.get('AI_PROVIDER', 'openai')}",
                f"AI_MODEL={self.config.get('AI_MODEL', 'gpt-4-turbo-preview')}",
            ])
            
            if "OPENAI_API_KEY" in self.config:
                lines.append(f"OPENAI_API_KEY={self.config['OPENAI_API_KEY']}")
            if "ANTHROPIC_API_KEY" in self.config:
                lines.append(f"ANTHROPIC_API_KEY={self.config['ANTHROPIC_API_KEY']}")
            if "AZURE_OPENAI_KEY" in self.config:
                lines.append(f"AZURE_OPENAI_KEY={self.config['AZURE_OPENAI_KEY']}")
                lines.append(f"AZURE_OPENAI_ENDPOINT={self.config['AZURE_OPENAI_ENDPOINT']}")
            
            lines.append("")
        
        # Stripe config
        if "STRIPE_SECRET_KEY" in self.config:
            lines.extend([
                "# =============================================================================",
                "# STRIPE CONFIGURATION",
                "# =============================================================================",
                "",
                f"STRIPE_SECRET_KEY={self.config.get('STRIPE_SECRET_KEY', '')}",
                f"STRIPE_WEBHOOK_SECRET={self.config.get('STRIPE_WEBHOOK_SECRET', '')}",
                f"STRIPE_PUBLISHABLE_KEY={self.config.get('STRIPE_PUBLISHABLE_KEY', '')}",
                "",
            ])
        
        env_path.write_text("\n".join(lines))
        self.print(f"  ✓ Generated {env_path}", style="green")

    def setup_demo_mode(self):
        """Setup demo mode configuration."""
        self.print("\n[bold cyan]Setting up Demo Mode...[/bold cyan]\n")
        
        self.config = {
            "APP_ENV": "development",
            "APP_DEBUG": "true",
            "DEMO_MODE": "true",
            "JIRA_URL": "https://demo.atlassian.net",
            "JIRA_EMAIL": "demo@jiraflow.dev",
            "JIRA_API_TOKEN": "demo-token",
            "AI_PROVIDER": "mock",
            "AI_MODEL": "mock-gpt-4",
        }
        
        env_path = self.project_root / ".env"
        
        lines = [
            "# JiraFlow Demo Environment",
            "# WARNING: Do not use in production!",
            "",
            "APP_ENV=development",
            "APP_DEBUG=true",
            f"APP_SECRET_KEY={secrets.token_urlsafe(32)}",
            "APP_URL=http://localhost:8000",
            "",
            "DATABASE_URL=postgresql://jiraflow:jiraflow@db:5432/jiraflow",
            "REDIS_URL=redis://redis:6379/0",
            "",
            "# Demo mode - no real integrations",
            "DEMO_MODE=true",
            "JIRA_URL=https://demo.atlassian.net",
            "JIRA_EMAIL=demo@jiraflow.dev",
            "JIRA_API_TOKEN=demo-token",
            "",
            "AI_PROVIDER=mock",
            "AI_MODEL=mock-gpt-4",
        ]
        
        env_path.write_text("\n".join(lines))
        self.print(f"  ✓ Demo mode configured", style="green")

    def start_services(self):
        """Start Docker services."""
        if self.confirm("\nStart JiraFlow services now?"):
            self.print("\n[bold]Starting services...[/bold]\n")
            
            os.chdir(self.project_root)
            
            # Try docker compose v2 first, fall back to v1
            if self._check_docker_compose_plugin():
                cmd = ["docker", "compose", "up", "-d"]
            else:
                cmd = ["docker-compose", "up", "-d"]
            
            try:
                subprocess.run(cmd, check=True)
                self.print("\n  ✓ Services started!", style="green")
                self.print("\n[bold]JiraFlow is now running at:[/bold]")
                self.print("  - API:      http://localhost:8000")
                self.print("  - Frontend: http://localhost:3000")
                self.print("  - Docs:     http://localhost:8000/docs")
            except subprocess.CalledProcessError as e:
                self.print(f"\n  ✗ Failed to start services: {e}", style="red")

    def print_next_steps(self):
        """Print next steps."""
        self.print("\n" + "=" * 60)
        self.print("[bold green]Setup Complete![/bold green]")
        self.print("=" * 60)
        
        steps = """
[bold]Next Steps:[/bold]

1. Start JiraFlow:
   docker compose up -d

2. Run database migrations:
   docker compose exec backend alembic upgrade head

3. Create an admin user:
   docker compose exec backend python -m jiraflow.cli create-admin

4. Configure webhooks:
   - Jira: Settings → Webhooks → Add
   - GitHub: Repo → Settings → Webhooks → Add

5. Open the dashboard:
   http://localhost:3000
"""
        self.print(steps)
        
        self.print("[bold]Documentation:[/bold] https://docs.jiraflow.dev")
        self.print("[bold]Support:[/bold] https://github.com/jiraflow/jiraflow/issues\n")

    def run(self):
        """Run the setup wizard."""
        self.print_banner()
        
        self.print("[bold]Welcome to the JiraFlow Setup Wizard![/bold]")
        self.print("This wizard will help you configure JiraFlow for your environment.\n")
        
        if not self.check_prerequisites():
            self.print("\n[red]Please install missing prerequisites and try again.[/red]")
            return 1
        
        mode = self.select_mode()
        
        if mode == "demo":
            self.setup_demo_mode()
        elif mode == "quick":
            self.collect_jira_config()
            self.collect_ai_config()
            self.generate_env_file()
        else:  # standard
            self.collect_jira_config()
            self.collect_github_config()
            self.collect_ai_config()
            self.collect_stripe_config()
            self.generate_env_file()
        
        self.start_services()
        self.print_next_steps()
        
        return 0


def main():
    """Main entry point."""
    wizard = SetupWizard()
    sys.exit(wizard.run())


if __name__ == "__main__":
    main()
