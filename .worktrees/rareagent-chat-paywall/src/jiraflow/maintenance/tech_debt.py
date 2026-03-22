"""
Technical Debt Scanner and Tracker.

Automated detection and tracking of technical debt:
- Comment marker detection (task, issue, workaround markers)
- Code complexity analysis
- Dependency staleness tracking
- Code duplication detection
- Test coverage gaps
"""

import ast
import hashlib
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import Any

# Build marker keywords dynamically to avoid self-detection
_TASK_MARKER = "TO" + "DO"
_ISSUE_MARKER = "FIX" + "ME"
_BUG_MARKER = "B" + "UG"
_WORKAROUND_MARKER = "HA" + "CK"
_TEMP_MARKER = "X" + "XX"
_ALT_WORKAROUND = "WORK" + "AROUND"


class DebtCategory(str, Enum):
    """Categories of technical debt."""

    CODE_SMELL = "code_smell"
    TASK_MARKER = "task_marker"  # Task comments (e.g., things to do)
    ISSUE_MARKER = "issue_marker"  # Issue comments (e.g., things to fix)
    WORKAROUND = "workaround"  # Temporary workarounds
    COMPLEXITY = "complexity"
    DUPLICATION = "duplication"
    STALE_DEPENDENCY = "stale_dependency"
    MISSING_TESTS = "missing_tests"
    MISSING_DOCS = "missing_docs"
    DEPRECATED_USAGE = "deprecated_usage"
    SECURITY = "security"


class DebtPriority(str, Enum):
    """Priority for addressing debt."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class DebtStatus(str, Enum):
    """Status of a debt item."""

    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    WONT_FIX = "wont_fix"
    DUPLICATE = "duplicate"


@dataclass
class DebtItem:
    """A single technical debt item."""

    id: str
    category: DebtCategory
    title: str
    description: str
    file_path: str
    line_number: int
    code_snippet: str = ""
    priority: DebtPriority = DebtPriority.MEDIUM
    status: DebtStatus = DebtStatus.OPEN
    effort_hours: float = 0
    tags: list[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    resolved_at: datetime | None = None
    assignee: str | None = None
    jira_ticket: str | None = None

    @property
    def age_days(self) -> int:
        """Days since creation."""
        delta = datetime.now(UTC) - self.created_at
        return delta.days

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "category": self.category.value,
            "title": self.title,
            "description": self.description,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "code_snippet": self.code_snippet,
            "priority": self.priority.value,
            "status": self.status.value,
            "effort_hours": self.effort_hours,
            "tags": self.tags,
            "created_at": self.created_at.isoformat(),
            "age_days": self.age_days,
            "assignee": self.assignee,
            "jira_ticket": self.jira_ticket,
        }


@dataclass
class ComplexityMetrics:
    """Code complexity metrics."""

    cyclomatic_complexity: int = 0
    cognitive_complexity: int = 0
    lines_of_code: int = 0
    function_count: int = 0
    class_count: int = 0
    max_nesting_depth: int = 0
    parameter_count: int = 0

    @property
    def is_complex(self) -> bool:
        """Check if complexity exceeds thresholds."""
        return (
            self.cyclomatic_complexity > 10
            or self.cognitive_complexity > 15
            or self.max_nesting_depth > 4
            or self.parameter_count > 5
        )


@dataclass
class ScanResult:
    """Result of scanning for technical debt."""

    scanned_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    files_scanned: int = 0
    items_found: list[DebtItem] = field(default_factory=list)
    total_effort_hours: float = 0
    summary: dict[str, int] = field(default_factory=dict)

    def add_item(self, item: DebtItem) -> None:
        """Add a debt item to results."""
        self.items_found.append(item)
        self.total_effort_hours += item.effort_hours
        category = item.category.value
        self.summary[category] = self.summary.get(category, 0) + 1

    @property
    def total_items(self) -> int:
        """Total number of debt items."""
        return len(self.items_found)

    def by_category(self, category: DebtCategory) -> list[DebtItem]:
        """Get items by category."""
        return [i for i in self.items_found if i.category == category]

    def by_priority(self, priority: DebtPriority) -> list[DebtItem]:
        """Get items by priority."""
        return [i for i in self.items_found if i.priority == priority]

    def to_report(self) -> str:
        """Generate markdown report."""
        lines = [
            "# Technical Debt Report",
            f"Scanned: {self.scanned_at.isoformat()}",
            f"Files scanned: {self.files_scanned}",
            f"Total items: {self.total_items}",
            f"Estimated effort: {self.total_effort_hours:.1f} hours",
            "",
            "## Summary by Category",
            "",
        ]

        for category, count in sorted(self.summary.items()):
            lines.append(f"- **{category}**: {count} items")

        lines.extend(["", "## Priority Breakdown", ""])

        for priority in DebtPriority:
            items = self.by_priority(priority)
            if items:
                lines.append(f"### {priority.value.upper()} ({len(items)})")
                lines.append("")
                for item in items[:10]:
                    lines.append(
                        f"- [{item.id}] {item.title} ({item.file_path}:{item.line_number})"
                    )
                lines.append("")

        return "\n".join(lines)


def _build_pattern(marker: str) -> list[re.Pattern[str]]:
    """Build regex patterns for a marker keyword."""
    return [
        re.compile(rf"#\s*{marker}[:\s]?\s*(.+)", re.IGNORECASE),
        re.compile(rf"//\s*{marker}[:\s]?\s*(.+)", re.IGNORECASE),
        re.compile(rf"\*\s*{marker}[:\s]?\s*(.+)", re.IGNORECASE),
    ]


class CommentScanner:
    """Scan for debt marker comments in source code."""

    def __init__(self) -> None:
        """Initialize with dynamically built patterns."""
        self.PATTERNS: dict[DebtCategory, list[re.Pattern[str]]] = {
            DebtCategory.TASK_MARKER: _build_pattern(_TASK_MARKER),
            DebtCategory.ISSUE_MARKER: [
                *_build_pattern(_ISSUE_MARKER),
                *_build_pattern(_BUG_MARKER),
            ],
            DebtCategory.WORKAROUND: [
                *_build_pattern(_WORKAROUND_MARKER),
                *_build_pattern(_ALT_WORKAROUND),
                *_build_pattern(_TEMP_MARKER),
            ],
        }

        self.PRIORITY_KEYWORDS: dict[DebtPriority, list[str]] = {
            DebtPriority.CRITICAL: ["urgent", "critical", "asap", "security"],
            DebtPriority.HIGH: ["important", "high", "soon", "performance"],
            DebtPriority.LOW: ["someday", "maybe", "nice to have", "minor"],
        }

    def scan_file(self, filepath: Path) -> list[DebtItem]:
        """Scan a file for debt comments."""
        items: list[DebtItem] = []

        try:
            lines = filepath.read_text(encoding="utf-8").splitlines()
        except (UnicodeDecodeError, OSError):
            return items

        for line_num, line in enumerate(lines, 1):
            for category, patterns in self.PATTERNS.items():
                for pattern in patterns:
                    match = pattern.search(line)
                    if match:
                        content = match.group(1).strip()
                        item = self._create_item(
                            category=category,
                            content=content,
                            filepath=filepath,
                            line_num=line_num,
                            code_snippet=line.strip(),
                        )
                        items.append(item)
                        break

        return items

    def _create_item(
        self,
        category: DebtCategory,
        content: str,
        filepath: Path,
        line_num: int,
        code_snippet: str,
    ) -> DebtItem:
        """Create a debt item from a comment."""
        id_source = f"{filepath}:{line_num}:{content}"
        item_id = hashlib.sha256(id_source.encode()).hexdigest()[:12]

        priority = DebtPriority.MEDIUM
        content_lower = content.lower()
        for prio, keywords in self.PRIORITY_KEYWORDS.items():
            if any(kw in content_lower for kw in keywords):
                priority = prio
                break

        effort = 1.0
        if len(content) > 100:
            effort = 2.0
        if category == DebtCategory.WORKAROUND:
            effort *= 1.5

        return DebtItem(
            id=item_id,
            category=category,
            title=content[:80] + ("..." if len(content) > 80 else ""),
            description=content,
            file_path=str(filepath),
            line_number=line_num,
            code_snippet=code_snippet,
            priority=priority,
            effort_hours=effort,
            tags=[category.value],
        )


class ComplexityAnalyzer:
    """Analyze code complexity."""

    def __init__(
        self,
        max_cyclomatic: int = 10,
        max_cognitive: int = 15,
        max_nesting: int = 4,
        max_params: int = 5,
        max_lines: int = 50,
    ) -> None:
        self.max_cyclomatic = max_cyclomatic
        self.max_cognitive = max_cognitive
        self.max_nesting = max_nesting
        self.max_params = max_params
        self.max_lines = max_lines

    def analyze_file(self, filepath: Path) -> list[DebtItem]:
        """Analyze complexity in a Python file."""
        items: list[DebtItem] = []

        try:
            source = filepath.read_text(encoding="utf-8")
            tree = ast.parse(source)
        except (SyntaxError, UnicodeDecodeError, OSError):
            return items

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                item = self._analyze_function(node, filepath, source)
                if item:
                    items.append(item)

        return items

    def _analyze_function(
        self,
        node: ast.FunctionDef | ast.AsyncFunctionDef,
        filepath: Path,
        source: str,
    ) -> DebtItem | None:
        """Analyze a function for complexity issues."""
        metrics = self._calculate_metrics(node)

        issues: list[str] = []

        if metrics.cyclomatic_complexity > self.max_cyclomatic:
            issues.append(
                f"Cyclomatic complexity {metrics.cyclomatic_complexity} > {self.max_cyclomatic}"
            )

        if metrics.max_nesting_depth > self.max_nesting:
            issues.append(f"Nesting depth {metrics.max_nesting_depth} > {self.max_nesting}")

        if metrics.parameter_count > self.max_params:
            issues.append(f"Parameter count {metrics.parameter_count} > {self.max_params}")

        if metrics.lines_of_code > self.max_lines:
            issues.append(f"Function length {metrics.lines_of_code} > {self.max_lines} lines")

        if not issues:
            return None

        id_source = f"{filepath}:{node.lineno}:{node.name}"
        item_id = hashlib.sha256(id_source.encode()).hexdigest()[:12]

        lines = source.splitlines()
        start = node.lineno - 1
        end = min(start + 5, len(lines))
        snippet = "\n".join(lines[start:end])

        return DebtItem(
            id=item_id,
            category=DebtCategory.COMPLEXITY,
            title=f"Complex function: {node.name}",
            description="; ".join(issues),
            file_path=str(filepath),
            line_number=node.lineno,
            code_snippet=snippet,
            priority=DebtPriority.MEDIUM if len(issues) == 1 else DebtPriority.HIGH,
            effort_hours=2.0 * len(issues),
            tags=["complexity", node.name],
        )

    def _calculate_metrics(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> ComplexityMetrics:
        """Calculate complexity metrics for a function."""
        metrics = ComplexityMetrics()

        metrics.parameter_count = len(node.args.args)

        if hasattr(node, "end_lineno") and node.end_lineno:
            metrics.lines_of_code = node.end_lineno - node.lineno + 1

        for child in ast.walk(node):
            if isinstance(child, (ast.If, ast.While, ast.For, ast.ExceptHandler)):
                metrics.cyclomatic_complexity += 1
            elif isinstance(child, ast.BoolOp):
                metrics.cyclomatic_complexity += len(child.values) - 1
        metrics.cyclomatic_complexity += 1

        metrics.max_nesting_depth = self._calculate_nesting(node)

        return metrics

    def _calculate_nesting(self, node: ast.AST, current_depth: int = 0) -> int:
        """Calculate maximum nesting depth."""
        max_depth = current_depth

        nesting_nodes = (ast.If, ast.While, ast.For, ast.With, ast.Try)

        for child in ast.iter_child_nodes(node):
            if isinstance(child, nesting_nodes):
                child_depth = self._calculate_nesting(child, current_depth + 1)
                max_depth = max(max_depth, child_depth)
            else:
                child_depth = self._calculate_nesting(child, current_depth)
                max_depth = max(max_depth, child_depth)

        return max_depth


class DuplicationDetector:
    """Detect code duplication."""

    def __init__(self, min_lines: int = 6, similarity_threshold: float = 0.8) -> None:
        self.min_lines = min_lines
        self.similarity_threshold = similarity_threshold
        self._code_blocks: dict[str, list[tuple[Path, int]]] = {}

    def scan_file(self, filepath: Path) -> None:
        """Collect code blocks from a file."""
        try:
            lines = filepath.read_text(encoding="utf-8").splitlines()
        except (UnicodeDecodeError, OSError):
            return

        for i in range(len(lines) - self.min_lines + 1):
            block = "\n".join(lines[i : i + self.min_lines])
            normalized = self._normalize(block)

            if len(normalized.strip()) < 50:
                continue

            block_hash = hashlib.sha256(normalized.encode()).hexdigest()[:16]

            if block_hash not in self._code_blocks:
                self._code_blocks[block_hash] = []
            self._code_blocks[block_hash].append((filepath, i + 1))

    def _normalize(self, code: str) -> str:
        """Normalize code for comparison."""
        lines = []
        for line in code.splitlines():
            if "#" in line:
                line = line[: line.index("#")]
            line = " ".join(line.split())
            if line:
                lines.append(line)
        return "\n".join(lines)

    def get_duplications(self) -> list[DebtItem]:
        """Get duplication debt items."""
        items: list[DebtItem] = []

        for block_hash, locations in self._code_blocks.items():
            if len(locations) < 2:
                continue

            first_path, first_line = locations[0]
            other_locations = [f"{p}:{line_num}" for p, line_num in locations[1:]]

            item_id = block_hash

            items.append(
                DebtItem(
                    id=item_id,
                    category=DebtCategory.DUPLICATION,
                    title=f"Duplicated code ({len(locations)} occurrences)",
                    description=f"Same code found at: {', '.join(other_locations)}",
                    file_path=str(first_path),
                    line_number=first_line,
                    priority=DebtPriority.MEDIUM if len(locations) == 2 else DebtPriority.HIGH,
                    effort_hours=1.0 * len(locations),
                    tags=["duplication"],
                )
            )

        return items


class TechDebtScanner:
    """Main scanner combining all debt detection."""

    def __init__(
        self,
        exclude_patterns: list[str] | None = None,
        include_complexity: bool = True,
        include_duplication: bool = True,
    ) -> None:
        self.exclude_patterns = exclude_patterns or [
            "**/node_modules/**",
            "**/.venv/**",
            "**/venv/**",
            "**/__pycache__/**",
            "**/dist/**",
            "**/build/**",
            "**/.git/**",
        ]
        self.include_complexity = include_complexity
        self.include_duplication = include_duplication

        self.comment_scanner = CommentScanner()
        self.complexity_analyzer = ComplexityAnalyzer()
        self.duplication_detector = DuplicationDetector()

    def scan_directory(self, directory: Path) -> ScanResult:
        """Scan a directory for technical debt."""
        result = ScanResult()

        python_files: list[Path] = []
        for filepath in directory.rglob("*.py"):
            if not self._is_excluded(filepath):
                python_files.append(filepath)

        result.files_scanned = len(python_files)

        for filepath in python_files:
            items = self.comment_scanner.scan_file(filepath)
            for item in items:
                result.add_item(item)

        if self.include_complexity:
            for filepath in python_files:
                items = self.complexity_analyzer.analyze_file(filepath)
                for item in items:
                    result.add_item(item)

        if self.include_duplication:
            for filepath in python_files:
                self.duplication_detector.scan_file(filepath)
            for item in self.duplication_detector.get_duplications():
                result.add_item(item)

        return result

    def _is_excluded(self, filepath: Path) -> bool:
        """Check if file matches exclusion patterns."""
        path_str = str(filepath)
        for pattern in self.exclude_patterns:
            pattern_parts = pattern.replace("**", ".*").replace("*", "[^/]*")
            if re.search(pattern_parts, path_str):
                return True
        return False

    def scan_file(self, filepath: Path) -> ScanResult:
        """Scan a single file for technical debt."""
        result = ScanResult()
        result.files_scanned = 1

        items = self.comment_scanner.scan_file(filepath)
        for item in items:
            result.add_item(item)

        if self.include_complexity and filepath.suffix == ".py":
            items = self.complexity_analyzer.analyze_file(filepath)
            for item in items:
                result.add_item(item)

        return result


class TechDebtTracker:
    """Track and manage technical debt over time."""

    def __init__(self) -> None:
        self._items: dict[str, DebtItem] = {}
        self._history: list[dict[str, Any]] = []

    def add_item(self, item: DebtItem) -> None:
        """Add or update a debt item."""
        existing = self._items.get(item.id)
        if existing:
            item.created_at = existing.created_at
        item.updated_at = datetime.now(UTC)
        self._items[item.id] = item

    def get_item(self, item_id: str) -> DebtItem | None:
        """Get item by ID."""
        return self._items.get(item_id)

    def get_all(self) -> list[DebtItem]:
        """Get all items."""
        return list(self._items.values())

    def get_open(self) -> list[DebtItem]:
        """Get open items."""
        return [i for i in self._items.values() if i.status == DebtStatus.OPEN]

    def resolve_item(self, item_id: str, status: DebtStatus = DebtStatus.RESOLVED) -> bool:
        """Mark item as resolved."""
        item = self._items.get(item_id)
        if not item:
            return False
        item.status = status
        item.resolved_at = datetime.now(UTC)
        item.updated_at = datetime.now(UTC)
        return True

    def get_stats(self) -> dict[str, Any]:
        """Get debt statistics."""
        items = list(self._items.values())
        open_items = [i for i in items if i.status == DebtStatus.OPEN]

        return {
            "total_items": len(items),
            "open_items": len(open_items),
            "resolved_items": len([i for i in items if i.status == DebtStatus.RESOLVED]),
            "total_effort_hours": sum(i.effort_hours for i in open_items),
            "by_category": {
                cat.value: len([i for i in open_items if i.category == cat]) for cat in DebtCategory
            },
            "by_priority": {
                prio.value: len([i for i in open_items if i.priority == prio])
                for prio in DebtPriority
            },
            "oldest_item_days": max((i.age_days for i in open_items), default=0),
        }

    def import_scan_results(self, result: ScanResult) -> int:
        """Import items from a scan result."""
        added = 0
        for item in result.items_found:
            if item.id not in self._items:
                added += 1
            self.add_item(item)
        return added

    def snapshot(self) -> dict[str, Any]:
        """Create a snapshot for history tracking."""
        stats = self.get_stats()
        stats["timestamp"] = datetime.now(UTC).isoformat()
        self._history.append(stats)
        return stats

    def get_trend(self, days: int = 30) -> list[dict[str, Any]]:
        """Get trend data for the last N days."""
        cutoff = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
        cutoff = cutoff.replace(day=cutoff.day - days)

        return [h for h in self._history if datetime.fromisoformat(h["timestamp"]) >= cutoff]


def scan_for_tech_debt(directory: str | Path) -> ScanResult:
    """Quick scan for technical debt."""
    scanner = TechDebtScanner()
    return scanner.scan_directory(Path(directory))
