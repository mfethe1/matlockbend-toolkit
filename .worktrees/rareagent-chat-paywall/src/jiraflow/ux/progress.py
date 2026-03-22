"""
Progress indicators and status displays.
"""

import asyncio
import sys
import time
from datetime import UTC, datetime
from enum import Enum
from typing import Any

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class ProgressStyle(str, Enum):
    """Styles for progress indicators."""

    BAR = "bar"
    SPINNER = "spinner"
    DOTS = "dots"
    PERCENTAGE = "percentage"
    BYTES = "bytes"


class ProgressState(BaseModel):
    """State of a progress indicator."""

    current: int = 0
    total: int = 100
    started_at: datetime = Field(default_factory=datetime.utcnow)
    message: str = ""
    unit: str = ""
    completed: bool = False
    error: str | None = None


class ProgressBar:
    """
    Progress bar for tracking task completion.

    Usage:
        bar = ProgressBar(total=100, description="Processing")
        for i in range(100):
            bar.update(1)
        bar.close()

    Or as context manager:
        with ProgressBar(total=100) as bar:
            for i in range(100):
                bar.update(1)
    """

    FRAMES = ["▏", "▎", "▍", "▌", "▋", "▊", "▉", "█"]

    def __init__(
        self,
        total: int = 100,
        description: str = "",
        width: int = 40,
        style: ProgressStyle = ProgressStyle.BAR,
        show_percentage: bool = True,
        show_eta: bool = True,
        show_speed: bool = True,
        unit: str = "it",
        file: Any = None,
    ):
        self.total = total
        self.description = description
        self.width = width
        self.style = style
        self.show_percentage = show_percentage
        self.show_eta = show_eta
        self.show_speed = show_speed
        self.unit = unit
        self.file = file or sys.stderr

        self.current = 0
        self.started_at = datetime.now(UTC)
        self._last_update = time.time()
        self._closed = False

    def update(self, n: int = 1, message: str = "") -> None:
        """Update progress by n steps."""
        if self._closed:
            return

        self.current = min(self.current + n, self.total)
        self._render(message)

    def set(self, n: int, message: str = "") -> None:
        """Set progress to specific value."""
        if self._closed:
            return

        self.current = min(n, self.total)
        self._render(message)

    def _render(self, message: str = "") -> None:
        """Render the progress bar."""
        now = time.time()
        elapsed = now - self._last_update

        # Rate limit updates to 10 FPS
        if elapsed < 0.1 and self.current < self.total:
            return

        self._last_update = now

        # Calculate progress
        progress = self.current / self.total if self.total > 0 else 0
        filled = int(self.width * progress)

        # Build progress bar
        if self.style == ProgressStyle.BAR:
            bar = "█" * filled + "░" * (self.width - filled)
        elif self.style == ProgressStyle.DOTS:
            bar = "●" * filled + "○" * (self.width - filled)
        else:
            bar = "=" * filled + "-" * (self.width - filled)

        # Build info string
        parts = []

        if self.description:
            parts.append(self.description)

        parts.append(f"[{bar}]")

        if self.show_percentage:
            parts.append(f"{progress * 100:.1f}%")

        parts.append(f"{self.current}/{self.total}")

        if self.show_speed and self.current > 0:
            elapsed_total = (datetime.now(UTC) - self.started_at).total_seconds()
            speed = self.current / elapsed_total if elapsed_total > 0 else 0
            parts.append(f"[{speed:.1f} {self.unit}/s]")

        if self.show_eta and self.current > 0 and self.current < self.total:
            elapsed_total = (datetime.now(UTC) - self.started_at).total_seconds()
            eta = (self.total - self.current) * elapsed_total / self.current
            parts.append(f"ETA: {self._format_time(eta)}")

        if message:
            parts.append(message)

        # Output
        line = " ".join(parts)
        self.file.write(f"\r{line}\033[K")
        self.file.flush()

        if self.current >= self.total:
            self.file.write("\n")
            self.file.flush()

    def _format_time(self, seconds: float) -> str:
        """Format seconds to human readable time."""
        if seconds < 60:
            return f"{seconds:.0f}s"
        elif seconds < 3600:
            return f"{seconds / 60:.0f}m {seconds % 60:.0f}s"
        else:
            hours = seconds / 3600
            minutes = (seconds % 3600) / 60
            return f"{hours:.0f}h {minutes:.0f}m"

    def close(self) -> None:
        """Close the progress bar."""
        if not self._closed:
            self._closed = True
            if self.current < self.total:
                self.file.write("\n")
                self.file.flush()

    def __enter__(self) -> "ProgressBar":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


class Spinner:
    """
    Spinner for indeterminate progress.

    Usage:
        with Spinner("Loading...") as spinner:
            await long_operation()
            spinner.text = "Almost done..."
    """

    FRAMES = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
    DOTS = [".", "..", "...", ""]
    ARROWS = ["←", "↖", "↑", "↗", "→", "↘", "↓", "↙"]

    def __init__(
        self,
        text: str = "Loading...",
        style: str = "spinner",
        file: Any = None,
    ):
        self.text = text
        self.style = style
        self.file = file or sys.stderr

        self._running = False
        self._task: asyncio.Task | None = None
        self._frame_idx = 0

        if style == "dots":
            self._frames = self.DOTS
        elif style == "arrows":
            self._frames = self.ARROWS
        else:
            self._frames = self.FRAMES

    async def _spin(self) -> None:
        """Spin animation loop."""
        while self._running:
            frame = self._frames[self._frame_idx % len(self._frames)]
            self.file.write(f"\r{frame} {self.text}\033[K")
            self.file.flush()
            self._frame_idx += 1
            await asyncio.sleep(0.1)

    def start(self) -> None:
        """Start the spinner."""
        self._running = True
        self._task = asyncio.create_task(self._spin())

    def stop(self, final_text: str = "") -> None:
        """Stop the spinner."""
        self._running = False

        if self._task:
            self._task.cancel()
            self._task = None

        if final_text:
            self.file.write(f"\r✓ {final_text}\033[K\n")
        else:
            self.file.write(f"\r✓ {self.text}\033[K\n")
        self.file.flush()

    def fail(self, error_text: str = "") -> None:
        """Stop spinner with failure indicator."""
        self._running = False

        if self._task:
            self._task.cancel()
            self._task = None

        if error_text:
            self.file.write(f"\r✗ {error_text}\033[K\n")
        else:
            self.file.write(f"\r✗ {self.text} - Failed\033[K\n")
        self.file.flush()

    def __enter__(self) -> "Spinner":
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type:
            self.fail(str(exc_val))
        else:
            self.stop()


class TaskProgress(BaseModel):
    """Progress state for a single task."""

    id: str
    name: str
    current: int = 0
    total: int = 100
    status: str = "pending"
    message: str = ""
    started_at: datetime | None = None
    completed_at: datetime | None = None


class MultiProgress:
    """
    Track progress of multiple concurrent tasks.

    Usage:
        multi = MultiProgress()
        task1 = multi.add_task("Downloading", total=100)
        task2 = multi.add_task("Processing", total=50)

        multi.update(task1, advance=10)
        multi.update(task2, advance=5)
    """

    def __init__(self, file: Any = None):
        self.file = file or sys.stderr
        self._tasks: dict[str, TaskProgress] = {}
        self._order: list[str] = []
        self._running = False

    def add_task(
        self,
        name: str,
        total: int = 100,
        task_id: str | None = None,
    ) -> str:
        """Add a task to track."""
        task_id = task_id or f"task_{len(self._tasks)}"

        task = TaskProgress(
            id=task_id,
            name=name,
            total=total,
        )
        self._tasks[task_id] = task
        self._order.append(task_id)

        return task_id

    def update(
        self,
        task_id: str,
        advance: int = 0,
        completed: int | None = None,
        message: str = "",
    ) -> None:
        """Update task progress."""
        task = self._tasks.get(task_id)
        if not task:
            return

        if task.started_at is None:
            task.started_at = datetime.now(UTC)
            task.status = "running"

        if completed is not None:
            task.current = completed
        else:
            task.current += advance

        task.message = message

        if task.current >= task.total:
            task.status = "completed"
            task.completed_at = datetime.now(UTC)

        self._render()

    def complete(self, task_id: str, message: str = "") -> None:
        """Mark task as completed."""
        task = self._tasks.get(task_id)
        if task:
            task.current = task.total
            task.status = "completed"
            task.completed_at = datetime.now(UTC)
            task.message = message
            self._render()

    def fail(self, task_id: str, error: str = "") -> None:
        """Mark task as failed."""
        task = self._tasks.get(task_id)
        if task:
            task.status = "failed"
            task.message = error
            self._render()

    def _render(self) -> None:
        """Render all task progress."""
        lines = []

        for task_id in self._order:
            task = self._tasks[task_id]
            progress = task.current / task.total if task.total > 0 else 0

            # Status indicator
            if task.status == "completed":
                indicator = "✓"
                color = "\033[92m"
            elif task.status == "failed":
                indicator = "✗"
                color = "\033[91m"
            elif task.status == "running":
                indicator = "●"
                color = "\033[94m"
            else:
                indicator = "○"
                color = "\033[90m"

            reset = "\033[0m"

            # Progress bar
            bar_width = 20
            filled = int(bar_width * progress)
            bar = "█" * filled + "░" * (bar_width - filled)

            # Build line
            line = f"{color}{indicator}{reset} {task.name}: [{bar}] {progress * 100:.0f}%"
            if task.message:
                line += f" - {task.message}"

            lines.append(line)

        # Move cursor up and clear
        if hasattr(self, "_last_lines"):
            self.file.write(f"\033[{self._last_lines}A")

        for line in lines:
            self.file.write(f"\r{line}\033[K\n")

        self._last_lines = len(lines)
        self.file.flush()

    def __enter__(self) -> "MultiProgress":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        pass


class ProgressManager:
    """
    Global progress manager for tracking operations.
    """

    def __init__(self):
        self._active: dict[str, ProgressBar | Spinner] = {}

    def create_bar(
        self,
        task_id: str,
        total: int = 100,
        description: str = "",
        **kwargs,
    ) -> ProgressBar:
        """Create a progress bar."""
        bar = ProgressBar(total=total, description=description, **kwargs)
        self._active[task_id] = bar
        return bar

    def create_spinner(
        self,
        task_id: str,
        text: str = "Loading...",
        **kwargs,
    ) -> Spinner:
        """Create a spinner."""
        spinner = Spinner(text=text, **kwargs)
        self._active[task_id] = spinner
        return spinner

    def update(self, task_id: str, n: int = 1, message: str = "") -> None:
        """Update progress for a task."""
        indicator = self._active.get(task_id)
        if isinstance(indicator, ProgressBar):
            indicator.update(n, message)

    def complete(self, task_id: str, message: str = "") -> None:
        """Complete a task."""
        indicator = self._active.get(task_id)
        if isinstance(indicator, ProgressBar):
            indicator.set(indicator.total)
            indicator.close()
        elif isinstance(indicator, Spinner):
            indicator.stop(message)

        self._active.pop(task_id, None)

    def fail(self, task_id: str, error: str = "") -> None:
        """Mark task as failed."""
        indicator = self._active.get(task_id)
        if isinstance(indicator, Spinner):
            indicator.fail(error)

        self._active.pop(task_id, None)


# Global progress manager
progress_manager = ProgressManager()
