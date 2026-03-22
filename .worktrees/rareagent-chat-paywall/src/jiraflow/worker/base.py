"""
Base classes and interfaces for worker tasks.
"""

from abc import ABC, abstractmethod
from typing import Any, ClassVar

from jiraflow.worker.types import TaskResult


class TaskHandler(ABC):
    """
    Abstract base class for domain-specific task handlers.

    Subclasses must implement `execute` and define `task_type`.
    """

    task_type: ClassVar[str]

    @abstractmethod
    async def execute(self, ctx: dict[str, Any], **kwargs: Any) -> TaskResult:
        """
        Execute the task logic.

        Args:
            ctx: Worker context (db, redis, etc.)
            **kwargs: Task arguments

        Returns:
            TaskResult dictionary
        """
        pass

    def get_task_name(self) -> str:
        """Get the unique name for this task type."""
        return self.task_type
