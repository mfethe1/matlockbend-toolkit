"""
Interactive CLI with command palette.
"""

import asyncio
import shlex
import sys
from collections.abc import Callable
from enum import Enum
from typing import Any, TypeVar

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()

T = TypeVar("T")


class CommandCategory(str, Enum):
    """Categories for organizing commands."""

    TICKET = "ticket"
    TRIAGE = "triage"
    INTEGRATION = "integration"
    ANALYTICS = "analytics"
    ADMIN = "admin"
    SYSTEM = "system"


class Command(BaseModel):
    """A CLI command definition."""

    name: str
    description: str
    category: CommandCategory = CommandCategory.SYSTEM
    aliases: list[str] = Field(default_factory=list)
    arguments: list[dict[str, Any]] = Field(default_factory=list)
    options: list[dict[str, Any]] = Field(default_factory=list)
    examples: list[str] = Field(default_factory=list)
    hidden: bool = False
    requires_auth: bool = False

    class Config:
        arbitrary_types_allowed = True


class CommandResult(BaseModel):
    """Result of command execution."""

    success: bool
    output: str = ""
    error: str | None = None
    data: Any = None
    execution_time_ms: float = 0


class CommandPalette:
    """
    Command palette for quick command discovery and execution.

    Features:
    - Fuzzy command search
    - Command history
    - Autocomplete suggestions
    - Keyboard shortcuts
    """

    def __init__(self):
        self._commands: dict[str, Command] = {}
        self._handlers: dict[str, Callable] = {}
        self._aliases: dict[str, str] = {}
        self._history: list[str] = []
        self._max_history = 100

    def register(
        self,
        name: str,
        handler: Callable,
        description: str = "",
        category: CommandCategory = CommandCategory.SYSTEM,
        aliases: list[str] | None = None,
        **kwargs,
    ) -> Command:
        """Register a command."""
        command = Command(
            name=name,
            description=description,
            category=category,
            aliases=aliases or [],
            **kwargs,
        )

        self._commands[name] = command
        self._handlers[name] = handler

        for alias in command.aliases:
            self._aliases[alias] = name

        return command

    def unregister(self, name: str) -> None:
        """Unregister a command."""
        command = self._commands.pop(name, None)
        self._handlers.pop(name, None)

        if command:
            for alias in command.aliases:
                self._aliases.pop(alias, None)

    def get_command(self, name: str) -> Command | None:
        """Get a command by name or alias."""
        if name in self._commands:
            return self._commands[name]

        if name in self._aliases:
            return self._commands.get(self._aliases[name])

        return None

    def search(self, query: str, limit: int = 10) -> list[Command]:
        """Search commands using fuzzy matching."""
        query = query.lower()
        results = []

        for name, command in self._commands.items():
            if command.hidden:
                continue

            score = 0

            # Exact match
            if query == name.lower():
                score = 100
            # Starts with
            elif name.lower().startswith(query):
                score = 80
            # Contains
            elif query in name.lower():
                score = 60
            # In description
            elif query in command.description.lower():
                score = 40
            # In aliases
            elif any(query in alias.lower() for alias in command.aliases):
                score = 50
            # Fuzzy match
            else:
                score = self._fuzzy_score(query, name.lower())

            if score > 20:
                results.append((score, command))

        results.sort(key=lambda x: x[0], reverse=True)
        return [cmd for _, cmd in results[:limit]]

    def _fuzzy_score(self, query: str, target: str) -> int:
        """Calculate fuzzy match score."""
        if not query:
            return 0

        score = 0
        query_idx = 0

        for char in target:
            if query_idx < len(query) and char == query[query_idx]:
                score += 10
                query_idx += 1

        return score if query_idx == len(query) else 0

    def get_suggestions(self, partial: str) -> list[str]:
        """Get autocomplete suggestions."""
        suggestions = []

        for name, command in self._commands.items():
            if name.startswith(partial) and not command.hidden:
                suggestions.append(name)

        for alias, name in self._aliases.items():
            if alias.startswith(partial):
                suggestions.append(alias)

        return sorted(set(suggestions))

    async def execute(self, input_str: str) -> CommandResult:
        """Execute a command from input string."""
        import time

        start_time = time.time()

        # Parse input
        try:
            parts = shlex.split(input_str)
        except ValueError as e:
            return CommandResult(
                success=False,
                error=f"Invalid input: {e}",
            )

        if not parts:
            return CommandResult(
                success=False,
                error="No command specified",
            )

        command_name = parts[0]
        args = parts[1:]

        # Find command
        command = self.get_command(command_name)
        if not command:
            similar = self.search(command_name, limit=3)
            suggestion = ""
            if similar:
                suggestion = f" Did you mean: {', '.join(c.name for c in similar)}?"

            return CommandResult(
                success=False,
                error=f"Unknown command: {command_name}.{suggestion}",
            )

        # Get handler
        handler = self._handlers.get(command.name)
        if not handler:
            return CommandResult(
                success=False,
                error=f"No handler for command: {command.name}",
            )

        # Add to history
        self._history.append(input_str)
        if len(self._history) > self._max_history:
            self._history = self._history[-self._max_history :]

        # Execute
        try:
            if asyncio.iscoroutinefunction(handler):
                result = await handler(*args)
            else:
                result = handler(*args)

            execution_time = (time.time() - start_time) * 1000

            if isinstance(result, CommandResult):
                result.execution_time_ms = execution_time
                return result

            return CommandResult(
                success=True,
                output=str(result) if result else "OK",
                data=result,
                execution_time_ms=execution_time,
            )

        except Exception as e:
            return CommandResult(
                success=False,
                error=str(e),
                execution_time_ms=(time.time() - start_time) * 1000,
            )

    def list_commands(
        self,
        category: CommandCategory | None = None,
        include_hidden: bool = False,
    ) -> list[Command]:
        """List all registered commands."""
        commands = list(self._commands.values())

        if not include_hidden:
            commands = [c for c in commands if not c.hidden]

        if category:
            commands = [c for c in commands if c.category == category]

        return sorted(commands, key=lambda c: c.name)

    def get_history(self, limit: int = 20) -> list[str]:
        """Get command history."""
        return self._history[-limit:]

    def clear_history(self) -> None:
        """Clear command history."""
        self._history.clear()


class InteractiveCLI:
    """
    Interactive command-line interface.

    Features:
    - REPL mode
    - Colored output
    - Tab completion
    - Command history navigation
    """

    def __init__(self, palette: CommandPalette | None = None):
        self.palette = palette or CommandPalette()
        self._running = False
        self._prompt = "jiraflow> "

    def set_prompt(self, prompt: str) -> None:
        """Set the CLI prompt."""
        self._prompt = prompt

    def print(self, message: str, style: str = "default") -> None:
        """Print styled output."""
        styles = {
            "default": "",
            "success": "\033[92m",  # Green
            "error": "\033[91m",  # Red
            "warning": "\033[93m",  # Yellow
            "info": "\033[94m",  # Blue
            "dim": "\033[90m",  # Gray
        }
        reset = "\033[0m"

        prefix = styles.get(style, "")
        print(f"{prefix}{message}{reset}")

    def print_table(
        self,
        headers: list[str],
        rows: list[list[str]],
        max_width: int | None = None,
    ) -> None:
        """Print a formatted table."""
        if not rows:
            return

        # Calculate column widths
        col_widths = [len(h) for h in headers]
        for row in rows:
            for i, cell in enumerate(row):
                if i < len(col_widths):
                    col_widths[i] = max(col_widths[i], len(str(cell)))

        # Apply max width
        if max_width:
            total = sum(col_widths) + len(col_widths) * 3
            if total > max_width:
                scale = max_width / total
                col_widths = [int(w * scale) for w in col_widths]

        # Print header
        header_line = " | ".join(
            h.ljust(col_widths[i])[: col_widths[i]] for i, h in enumerate(headers)
        )
        self.print(header_line, "info")
        self.print("-" * len(header_line), "dim")

        # Print rows
        for row in rows:
            row_line = " | ".join(
                str(cell).ljust(col_widths[i])[: col_widths[i]] for i, cell in enumerate(row)
            )
            self.print(row_line)

    def print_result(self, result: CommandResult) -> None:
        """Print command result."""
        if result.success:
            if result.output:
                self.print(result.output, "success")
            self.print(f"({result.execution_time_ms:.1f}ms)", "dim")
        else:
            self.print(f"Error: {result.error}", "error")

    async def run_interactive(self) -> None:
        """Run interactive REPL mode."""
        self._running = True

        self.print("JiraFlow Interactive CLI", "info")
        self.print("Type 'help' for commands, 'exit' to quit", "dim")
        self.print("")

        while self._running:
            try:
                # Read input
                line = input(self._prompt).strip()

                if not line:
                    continue

                # Built-in commands
                if line.lower() in ("exit", "quit", "q"):
                    self._running = False
                    self.print("Goodbye!", "info")
                    break

                if line.lower() == "clear":
                    print("\033[2J\033[H", end="")
                    continue

                if line.lower() == "history":
                    for i, cmd in enumerate(self.palette.get_history(), 1):
                        self.print(f"  {i}. {cmd}", "dim")
                    continue

                # Execute command
                result = await self.palette.execute(line)
                self.print_result(result)

            except KeyboardInterrupt:
                self.print("\nUse 'exit' to quit", "warning")

            except EOFError:
                self._running = False
                break

    def run_once(self, command: str) -> None:
        """Run a single command."""
        result = asyncio.get_event_loop().run_until_complete(self.palette.execute(command))
        self.print_result(result)

        if not result.success:
            sys.exit(1)


# Global CLI application
cli_app = InteractiveCLI()

# Register built-in commands
cli_app.palette.register(
    "help",
    lambda *args: _help_command(cli_app.palette, *args),
    description="Show help for commands",
    category=CommandCategory.SYSTEM,
    aliases=["?", "h"],
    examples=["help", "help ticket", "help create"],
)

cli_app.palette.register(
    "version",
    lambda: "JiraFlow v0.1.0",
    description="Show version information",
    category=CommandCategory.SYSTEM,
    aliases=["v", "--version"],
)

cli_app.palette.register(
    "status",
    lambda: "System operational",
    description="Show system status",
    category=CommandCategory.SYSTEM,
)


def _help_command(palette: CommandPalette, *args) -> str:
    """Built-in help command."""
    if args:
        # Help for specific command
        command = palette.get_command(args[0])
        if command:
            lines = [
                f"\n{command.name} - {command.description}",
                "",
            ]
            if command.aliases:
                lines.append(f"Aliases: {', '.join(command.aliases)}")
            if command.examples:
                lines.append("\nExamples:")
                for ex in command.examples:
                    lines.append(f"  {ex}")
            return "\n".join(lines)
        return f"Unknown command: {args[0]}"

    # List all commands by category
    lines = ["\nAvailable Commands:\n"]

    for category in CommandCategory:
        commands = palette.list_commands(category=category)
        if commands:
            lines.append(f"  {category.value.upper()}")
            for cmd in commands:
                aliases = f" ({', '.join(cmd.aliases)})" if cmd.aliases else ""
                lines.append(f"    {cmd.name}{aliases} - {cmd.description}")
            lines.append("")

    return "\n".join(lines)
