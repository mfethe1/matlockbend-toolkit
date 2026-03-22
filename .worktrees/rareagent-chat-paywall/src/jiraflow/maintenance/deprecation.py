"""
Deprecation Management System.

Tracks deprecated APIs, features, and code with sunset dates,
migration paths, and usage monitoring for safe sunsetting.
"""

import ast
import functools
import inspect
import warnings
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, TypeVar

F = TypeVar("F", bound=Callable[..., Any])


class DeprecationSeverity(str, Enum):
    """Severity level for deprecations."""

    INFO = "info"  # Informational, no immediate action needed
    WARNING = "warning"  # Should migrate soon
    CRITICAL = "critical"  # Must migrate before sunset
    REMOVED = "removed"  # Already removed, will error


class DeprecationStatus(str, Enum):
    """Status of a deprecation."""

    ACTIVE = "active"  # Currently deprecated but still works
    SUNSET = "sunset"  # Past sunset date, may stop working
    REMOVED = "removed"  # Functionality removed


@dataclass
class MigrationStep:
    """A step in a migration path."""

    order: int
    description: str
    code_before: str = ""
    code_after: str = ""
    automated: bool = False  # Can be auto-migrated
    validation: str = ""  # How to validate the migration


@dataclass
class MigrationPath:
    """Migration path from deprecated to replacement."""

    from_version: str
    to_version: str
    steps: list[MigrationStep] = field(default_factory=list)
    breaking_changes: list[str] = field(default_factory=list)
    estimated_effort: str = "low"  # low, medium, high
    documentation_url: str = ""

    def to_markdown(self) -> str:
        """Generate migration guide in markdown."""
        lines = [
            f"# Migration: {self.from_version} → {self.to_version}",
            "",
            f"**Estimated Effort:** {self.estimated_effort}",
            "",
        ]

        if self.breaking_changes:
            lines.extend(["## Breaking Changes", ""])
            for change in self.breaking_changes:
                lines.append(f"- {change}")
            lines.append("")

        lines.extend(["## Migration Steps", ""])
        for step in sorted(self.steps, key=lambda s: s.order):
            lines.append(f"### Step {step.order}: {step.description}")
            lines.append("")
            if step.code_before:
                lines.extend(["**Before:**", "```python", step.code_before, "```", ""])
            if step.code_after:
                lines.extend(["**After:**", "```python", step.code_after, "```", ""])
            if step.validation:
                lines.append(f"**Validation:** {step.validation}")
            lines.append("")

        if self.documentation_url:
            lines.extend(["## Documentation", "", f"See: {self.documentation_url}"])

        return "\n".join(lines)


@dataclass
class DeprecationUsage:
    """Tracks usage of a deprecated item."""

    item_id: str
    caller_location: str  # file:line
    caller_function: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))
    stack_trace: str = ""


@dataclass
class Deprecation:
    """A deprecation record."""

    id: str
    name: str
    kind: str  # function, class, method, parameter, module
    deprecated_in: str  # Version deprecated
    sunset_date: datetime | None = None
    removed_in: str | None = None  # Version it will be/was removed
    replacement: str | None = None  # What to use instead
    reason: str = ""
    migration_path: MigrationPath | None = None
    severity: DeprecationSeverity = DeprecationSeverity.WARNING
    status: DeprecationStatus = DeprecationStatus.ACTIVE
    tags: list[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    usage_count: int = 0
    last_used: datetime | None = None

    @property
    def days_until_sunset(self) -> int | None:
        """Days until sunset, negative if past."""
        if not self.sunset_date:
            return None
        delta = self.sunset_date - datetime.now(UTC)
        return delta.days

    @property
    def is_past_sunset(self) -> bool:
        """Check if past sunset date."""
        if not self.sunset_date:
            return False
        return datetime.now(UTC) > self.sunset_date

    def to_warning_message(self) -> str:
        """Generate deprecation warning message."""
        parts = [f"{self.name} is deprecated"]

        if self.deprecated_in:
            parts.append(f"since version {self.deprecated_in}")

        if self.removed_in:
            parts.append(f"and will be removed in {self.removed_in}")
        elif self.sunset_date:
            days = self.days_until_sunset
            if days is not None and days > 0:
                parts.append(f"and will be removed in {days} days")
            elif days is not None:
                parts.append(f"and was scheduled for removal {abs(days)} days ago")

        if self.replacement:
            parts.append(f"Use {self.replacement} instead")

        if self.reason:
            parts.append(f"Reason: {self.reason}")

        return ". ".join(parts) + "."


class DeprecationRegistry:
    """Central registry for all deprecations."""

    _instance: "DeprecationRegistry | None" = None

    def __init__(self) -> None:
        self._deprecations: dict[str, Deprecation] = {}
        self._usage_log: list[DeprecationUsage] = []
        self._enabled = True

    @classmethod
    def get_instance(cls) -> "DeprecationRegistry":
        """Get singleton instance."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def register(self, deprecation: Deprecation) -> None:
        """Register a deprecation."""
        self._deprecations[deprecation.id] = deprecation

    def get(self, deprecation_id: str) -> Deprecation | None:
        """Get deprecation by ID."""
        return self._deprecations.get(deprecation_id)

    def get_all(self) -> list[Deprecation]:
        """Get all deprecations."""
        return list(self._deprecations.values())

    def get_by_status(self, status: DeprecationStatus) -> list[Deprecation]:
        """Get deprecations by status."""
        return [d for d in self._deprecations.values() if d.status == status]

    def get_by_severity(self, severity: DeprecationSeverity) -> list[Deprecation]:
        """Get deprecations by severity."""
        return [d for d in self._deprecations.values() if d.severity == severity]

    def get_approaching_sunset(self, days: int = 30) -> list[Deprecation]:
        """Get deprecations approaching sunset within N days."""
        result = []
        for dep in self._deprecations.values():
            if dep.days_until_sunset is not None:
                if 0 <= dep.days_until_sunset <= days:
                    result.append(dep)
        return sorted(result, key=lambda d: d.days_until_sunset or 0)

    def get_past_sunset(self) -> list[Deprecation]:
        """Get deprecations past their sunset date."""
        return [d for d in self._deprecations.values() if d.is_past_sunset]

    def log_usage(self, deprecation_id: str, caller_info: str = "") -> None:
        """Log usage of a deprecated item."""
        dep = self._deprecations.get(deprecation_id)
        if not dep:
            return

        # Get caller info from stack
        frame = inspect.currentframe()
        caller_location = "unknown"
        caller_function = "unknown"

        if frame and frame.f_back and frame.f_back.f_back:
            caller_frame = frame.f_back.f_back
            caller_location = f"{caller_frame.f_code.co_filename}:{caller_frame.f_lineno}"
            caller_function = caller_frame.f_code.co_name

        usage = DeprecationUsage(
            item_id=deprecation_id,
            caller_location=caller_location,
            caller_function=caller_function,
        )
        self._usage_log.append(usage)

        # Update deprecation stats
        dep.usage_count += 1
        dep.last_used = datetime.now(UTC)

    def get_usage_stats(self) -> dict[str, dict[str, Any]]:
        """Get usage statistics for all deprecations."""
        stats: dict[str, dict[str, Any]] = {}
        for dep in self._deprecations.values():
            stats[dep.id] = {
                "name": dep.name,
                "usage_count": dep.usage_count,
                "last_used": dep.last_used.isoformat() if dep.last_used else None,
                "days_until_sunset": dep.days_until_sunset,
                "severity": dep.severity.value,
            }
        return stats

    def generate_report(self) -> str:
        """Generate deprecation report."""
        lines = [
            "# Deprecation Report",
            f"Generated: {datetime.now(UTC).isoformat()}",
            "",
            f"Total deprecations: {len(self._deprecations)}",
            "",
        ]

        # Critical items
        critical = self.get_by_severity(DeprecationSeverity.CRITICAL)
        if critical:
            lines.extend(["## Critical Deprecations", ""])
            for dep in critical:
                lines.append(f"- **{dep.name}**: {dep.to_warning_message()}")
            lines.append("")

        # Approaching sunset
        approaching = self.get_approaching_sunset(30)
        if approaching:
            lines.extend(["## Approaching Sunset (30 days)", ""])
            for dep in approaching:
                lines.append(f"- **{dep.name}**: {dep.days_until_sunset} days remaining")
            lines.append("")

        # Past sunset
        past = self.get_past_sunset()
        if past:
            lines.extend(["## Past Sunset (Action Required)", ""])
            for dep in past:
                days = abs(dep.days_until_sunset or 0)
                lines.append(f"- **{dep.name}**: {days} days overdue")
            lines.append("")

        # Most used
        most_used = sorted(
            self._deprecations.values(),
            key=lambda d: d.usage_count,
            reverse=True,
        )[:10]
        if most_used:
            lines.extend(["## Most Used Deprecations", ""])
            for dep in most_used:
                if dep.usage_count > 0:
                    lines.append(f"- **{dep.name}**: {dep.usage_count} usages")
            lines.append("")

        return "\n".join(lines)

    def clear(self) -> None:
        """Clear all registrations (for testing)."""
        self._deprecations.clear()
        self._usage_log.clear()


def deprecated(
    deprecated_in: str,
    removed_in: str | None = None,
    sunset_date: datetime | None = None,
    replacement: str | None = None,
    reason: str = "",
    severity: DeprecationSeverity = DeprecationSeverity.WARNING,
) -> Callable[[F], F]:
    """
    Decorator to mark functions/methods as deprecated.

    Usage:
        @deprecated(
            deprecated_in="1.0.0",
            removed_in="2.0.0",
            replacement="new_function",
            reason="Replaced with better implementation",
        )
        def old_function():
            pass
    """

    def decorator(func: F) -> F:
        # Register the deprecation
        dep_id = f"{func.__module__}.{func.__qualname__}"
        deprecation = Deprecation(
            id=dep_id,
            name=func.__qualname__,
            kind="function" if "." not in func.__qualname__ else "method",
            deprecated_in=deprecated_in,
            removed_in=removed_in,
            sunset_date=sunset_date,
            replacement=replacement,
            reason=reason,
            severity=severity,
        )
        DeprecationRegistry.get_instance().register(deprecation)

        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            # Log usage
            DeprecationRegistry.get_instance().log_usage(dep_id)

            # Emit warning
            warnings.warn(
                deprecation.to_warning_message(),
                DeprecationWarning,
                stacklevel=2,
            )

            return func(*args, **kwargs)

        return wrapper  # type: ignore

    return decorator


def deprecated_parameter(
    param_name: str,
    deprecated_in: str,
    removed_in: str | None = None,
    replacement: str | None = None,
    reason: str = "",
) -> Callable[[F], F]:
    """
    Decorator to mark specific parameters as deprecated.

    Usage:
        @deprecated_parameter(
            param_name="old_param",
            deprecated_in="1.0.0",
            replacement="new_param",
        )
        def function(old_param=None, new_param=None):
            pass
    """

    def decorator(func: F) -> F:
        dep_id = f"{func.__module__}.{func.__qualname__}.{param_name}"
        deprecation = Deprecation(
            id=dep_id,
            name=f"{func.__qualname__}(... {param_name}=...)",
            kind="parameter",
            deprecated_in=deprecated_in,
            removed_in=removed_in,
            replacement=replacement,
            reason=reason,
            severity=DeprecationSeverity.WARNING,
        )
        DeprecationRegistry.get_instance().register(deprecation)

        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            if param_name in kwargs:
                DeprecationRegistry.get_instance().log_usage(dep_id)
                warnings.warn(
                    deprecation.to_warning_message(),
                    DeprecationWarning,
                    stacklevel=2,
                )
            return func(*args, **kwargs)

        return wrapper  # type: ignore

    return decorator


class DeprecatedClass:
    """
    Mixin for deprecated classes.

    Usage:
        class OldClass(DeprecatedClass):
            _deprecated_in = "1.0.0"
            _removed_in = "2.0.0"
            _replacement = "NewClass"
    """

    _deprecated_in: str = ""
    _removed_in: str | None = None
    _replacement: str | None = None
    _reason: str = ""
    _deprecation_registered: bool = False

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)

        if cls._deprecated_in and not cls._deprecation_registered:
            dep_id = f"{cls.__module__}.{cls.__qualname__}"
            deprecation = Deprecation(
                id=dep_id,
                name=cls.__qualname__,
                kind="class",
                deprecated_in=cls._deprecated_in,
                removed_in=cls._removed_in,
                replacement=cls._replacement,
                reason=cls._reason,
                severity=DeprecationSeverity.WARNING,
            )
            DeprecationRegistry.get_instance().register(deprecation)
            cls._deprecation_registered = True

    def __new__(cls, *args: Any, **kwargs: Any) -> Any:
        if cls._deprecated_in:
            dep_id = f"{cls.__module__}.{cls.__qualname__}"
            DeprecationRegistry.get_instance().log_usage(dep_id)
            dep = DeprecationRegistry.get_instance().get(dep_id)
            if dep:
                warnings.warn(
                    dep.to_warning_message(),
                    DeprecationWarning,
                    stacklevel=2,
                )
        return super().__new__(cls)


class DeprecationScanner:
    """Scan codebase for deprecated usage."""

    def __init__(self, registry: DeprecationRegistry | None = None) -> None:
        self.registry = registry or DeprecationRegistry.get_instance()
        self._deprecated_names: set[str] = set()

    def _collect_deprecated_names(self) -> None:
        """Collect names of all deprecated items."""
        for dep in self.registry.get_all():
            # Extract simple name from qualified name
            name = dep.name.split(".")[-1]
            if "(" in name:
                name = name.split("(")[0]
            self._deprecated_names.add(name)

    def scan_file(self, filepath: Path) -> list[dict[str, Any]]:
        """Scan a Python file for deprecated usage."""
        self._collect_deprecated_names()
        findings: list[dict[str, Any]] = []

        try:
            source = filepath.read_text(encoding="utf-8")
            tree = ast.parse(source)
        except (SyntaxError, UnicodeDecodeError):
            return findings

        for node in ast.walk(tree):
            # Check function calls
            if isinstance(node, ast.Call):
                func_name = self._get_call_name(node)
                if func_name and func_name in self._deprecated_names:
                    findings.append(
                        {
                            "file": str(filepath),
                            "line": node.lineno,
                            "name": func_name,
                            "type": "call",
                        }
                    )

            # Check imports
            if isinstance(node, ast.ImportFrom):
                if node.names:
                    for alias in node.names:
                        if alias.name in self._deprecated_names:
                            findings.append(
                                {
                                    "file": str(filepath),
                                    "line": node.lineno,
                                    "name": alias.name,
                                    "type": "import",
                                }
                            )

        return findings

    def _get_call_name(self, node: ast.Call) -> str | None:
        """Extract function name from call node."""
        if isinstance(node.func, ast.Name):
            return node.func.id
        if isinstance(node.func, ast.Attribute):
            return node.func.attr
        return None

    def scan_directory(self, directory: Path) -> list[dict[str, Any]]:
        """Scan all Python files in directory."""
        all_findings: list[dict[str, Any]] = []

        for filepath in directory.rglob("*.py"):
            findings = self.scan_file(filepath)
            all_findings.extend(findings)

        return all_findings


# Convenience functions
def get_deprecation_registry() -> DeprecationRegistry:
    """Get the global deprecation registry."""
    return DeprecationRegistry.get_instance()


def register_deprecation(
    name: str,
    kind: str,
    deprecated_in: str,
    removed_in: str | None = None,
    sunset_days: int | None = None,
    replacement: str | None = None,
    reason: str = "",
    severity: DeprecationSeverity = DeprecationSeverity.WARNING,
) -> Deprecation:
    """
    Register a deprecation manually.

    Args:
        name: Name of deprecated item
        kind: Type (function, class, module, etc.)
        deprecated_in: Version where deprecated
        removed_in: Version where will be removed
        sunset_days: Days until sunset (alternative to removed_in)
        replacement: What to use instead
        reason: Why deprecated
        severity: Severity level

    Returns:
        The created Deprecation object
    """
    sunset_date = None
    if sunset_days:
        sunset_date = datetime.now(UTC) + timedelta(days=sunset_days)

    deprecation = Deprecation(
        id=name,
        name=name,
        kind=kind,
        deprecated_in=deprecated_in,
        removed_in=removed_in,
        sunset_date=sunset_date,
        replacement=replacement,
        reason=reason,
        severity=severity,
    )

    get_deprecation_registry().register(deprecation)
    return deprecation
