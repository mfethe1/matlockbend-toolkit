"""
AI-Powered Code Review System.

Automated code analysis, quality scoring, security scanning,
best practice enforcement, and intelligent review suggestions.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

# =============================================================================
# Enums
# =============================================================================


class IssueSeverity(str, Enum):
    """Code issue severity levels."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class IssueCategory(str, Enum):
    """Code issue categories."""

    SECURITY = "security"
    PERFORMANCE = "performance"
    MAINTAINABILITY = "maintainability"
    RELIABILITY = "reliability"
    STYLE = "style"
    COMPLEXITY = "complexity"
    DOCUMENTATION = "documentation"
    TESTING = "testing"
    BEST_PRACTICE = "best_practice"
    DEPRECATED = "deprecated"


class ReviewStatus(str, Enum):
    """Review status."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    APPROVED = "approved"
    CHANGES_REQUESTED = "changes_requested"


class FileType(str, Enum):
    """Supported file types."""

    PYTHON = "python"
    JAVASCRIPT = "javascript"
    TYPESCRIPT = "typescript"
    JAVA = "java"
    GO = "go"
    RUST = "rust"
    SQL = "sql"
    YAML = "yaml"
    JSON = "json"
    MARKDOWN = "markdown"
    OTHER = "other"


# =============================================================================
# Models
# =============================================================================


class CodeLocation(BaseModel):
    """Location in code."""

    file_path: str
    start_line: int
    end_line: int = 0
    start_column: int = 0
    end_column: int = 0

    def __post_init__(self) -> None:
        if self.end_line == 0:
            self.end_line = self.start_line


class CodeIssue(BaseModel):
    """Code review issue."""

    issue_id: str = Field(default_factory=lambda: str(uuid4()))
    category: IssueCategory
    severity: IssueSeverity
    rule_id: str = ""
    title: str
    description: str
    location: CodeLocation
    suggestion: str = ""
    suggested_fix: str = ""
    documentation_url: str = ""
    is_auto_fixable: bool = False
    confidence: float = 1.0  # 0-1
    tags: list[str] = Field(default_factory=list)


class CodeMetrics(BaseModel):
    """Code quality metrics."""

    file_path: str
    lines_of_code: int = 0
    lines_of_comments: int = 0
    blank_lines: int = 0
    cyclomatic_complexity: float = 0.0
    cognitive_complexity: float = 0.0
    maintainability_index: float = 100.0
    test_coverage: float = 0.0
    duplicate_lines: int = 0
    function_count: int = 0
    class_count: int = 0
    avg_function_length: float = 0.0
    max_function_length: int = 0


class QualityScore(BaseModel):
    """Overall quality score."""

    score_id: str = Field(default_factory=lambda: str(uuid4()))
    overall_score: float = 100.0  # 0-100
    security_score: float = 100.0
    performance_score: float = 100.0
    maintainability_score: float = 100.0
    reliability_score: float = 100.0
    style_score: float = 100.0
    test_score: float = 100.0
    documentation_score: float = 100.0
    grade: str = "A"  # A, B, C, D, F
    trend: str = "stable"  # improving, stable, declining


class ReviewComment(BaseModel):
    """Human review comment."""

    comment_id: str = Field(default_factory=lambda: str(uuid4()))
    author_id: str
    location: CodeLocation | None = None
    content: str
    is_blocking: bool = False
    is_resolved: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)
    resolved_at: datetime | None = None
    resolved_by: str = ""


class FileReview(BaseModel):
    """Review for a single file."""

    file_path: str
    file_type: FileType
    issues: list[CodeIssue] = Field(default_factory=list)
    metrics: CodeMetrics | None = None
    comments: list[ReviewComment] = Field(default_factory=list)
    lines_added: int = 0
    lines_removed: int = 0
    is_new_file: bool = False


class CodeReview(BaseModel):
    """Complete code review."""

    review_id: str = Field(default_factory=lambda: str(uuid4()))
    pull_request_id: str = ""
    commit_sha: str = ""
    status: ReviewStatus = ReviewStatus.PENDING
    file_reviews: list[FileReview] = Field(default_factory=list)
    quality_score: QualityScore | None = None
    summary: str = ""
    auto_approved: bool = False
    reviewer_id: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    def total_issues(self) -> int:
        """Get total issue count."""
        return sum(len(f.issues) for f in self.file_reviews)

    def critical_issues(self) -> int:
        """Get critical issue count."""
        return sum(
            1 for f in self.file_reviews for i in f.issues if i.severity == IssueSeverity.CRITICAL
        )


class ReviewRule(BaseModel):
    """Code review rule."""

    rule_id: str
    name: str
    description: str
    category: IssueCategory
    severity: IssueSeverity
    pattern: str = ""  # Regex pattern
    file_types: list[FileType] = Field(default_factory=list)
    is_enabled: bool = True
    auto_fix_template: str = ""
    documentation_url: str = ""


# =============================================================================
# Pattern Analyzer
# =============================================================================


@dataclass
class PatternAnalyzer:
    """Analyzes code for pattern-based issues."""

    rules: list[ReviewRule] = field(default_factory=list)

    def __post_init__(self) -> None:
        """Initialize with default rules."""
        self.rules = self._default_rules()

    def _default_rules(self) -> list[ReviewRule]:
        """Get default review rules."""
        return [
            # Security rules
            ReviewRule(
                rule_id="SEC001",
                name="Hardcoded Secret",
                description="Potential hardcoded secret or API key detected",
                category=IssueCategory.SECURITY,
                severity=IssueSeverity.CRITICAL,
                pattern=r'(api[_-]?key|secret|password|token)\s*=\s*["\'][^"\']{8,}["\']',
                file_types=[FileType.PYTHON, FileType.JAVASCRIPT, FileType.TYPESCRIPT],
            ),
            ReviewRule(
                rule_id="SEC002",
                name="SQL Injection Risk",
                description="Potential SQL injection vulnerability",
                category=IssueCategory.SECURITY,
                severity=IssueSeverity.CRITICAL,
                pattern=r'execute\s*\(\s*["\'].*%s.*["\']|f["\'].*SELECT.*\{',
                file_types=[FileType.PYTHON],
            ),
            ReviewRule(
                rule_id="SEC003",
                name="Eval Usage",
                description="Use of eval() is dangerous",
                category=IssueCategory.SECURITY,
                severity=IssueSeverity.HIGH,
                pattern=r"\beval\s*\(",
                file_types=[FileType.PYTHON, FileType.JAVASCRIPT],
            ),
            # Performance rules
            ReviewRule(
                rule_id="PERF001",
                name="N+1 Query Pattern",
                description="Potential N+1 query pattern detected",
                category=IssueCategory.PERFORMANCE,
                severity=IssueSeverity.MEDIUM,
                pattern=r"for\s+\w+\s+in\s+.*:\s*\n\s*.*\.query\(",
                file_types=[FileType.PYTHON],
            ),
            ReviewRule(
                rule_id="PERF002",
                name="Synchronous Sleep",
                description="Synchronous sleep in async code",
                category=IssueCategory.PERFORMANCE,
                severity=IssueSeverity.MEDIUM,
                pattern=r"time\.sleep\s*\(",
                file_types=[FileType.PYTHON],
            ),
            # Maintainability rules
            ReviewRule(
                rule_id="MAINT001",
                name="Magic Number",
                description="Magic number should be a named constant",
                category=IssueCategory.MAINTAINABILITY,
                severity=IssueSeverity.LOW,
                pattern=r'(?<!["\'\w])\d{3,}(?!["\'\w])',
                file_types=[FileType.PYTHON, FileType.JAVASCRIPT, FileType.TYPESCRIPT],
            ),
            ReviewRule(
                rule_id="MAINT002",
                name="Long Function",
                description="Function is too long (>50 lines)",
                category=IssueCategory.COMPLEXITY,
                severity=IssueSeverity.MEDIUM,
                pattern=r"def\s+\w+\s*\([^)]*\)\s*(?:->.*)?:\s*\n(?:.*\n){50,}",
                file_types=[FileType.PYTHON],
            ),
            ReviewRule(
                rule_id="MAINT003",
                name="Broad Exception",
                description="Avoid catching broad exceptions",
                category=IssueCategory.RELIABILITY,
                severity=IssueSeverity.MEDIUM,
                pattern=r"except\s*:\s*$|except\s+Exception\s*:",
                file_types=[FileType.PYTHON],
            ),
            # Style rules
            ReviewRule(
                rule_id="STYLE001",
                name="TODO Comment",
                description="TODO comment found - consider creating a ticket",
                category=IssueCategory.STYLE,
                severity=IssueSeverity.INFO,
                pattern=r"#\s*TODO|//\s*TODO",
                file_types=[FileType.PYTHON, FileType.JAVASCRIPT, FileType.TYPESCRIPT],
            ),
            ReviewRule(
                rule_id="STYLE002",
                name="Debug Statement",
                description="Debug statement should be removed",
                category=IssueCategory.STYLE,
                severity=IssueSeverity.LOW,
                pattern=r"print\s*\(|console\.log\s*\(|debugger",
                file_types=[FileType.PYTHON, FileType.JAVASCRIPT, FileType.TYPESCRIPT],
            ),
            # Documentation rules
            ReviewRule(
                rule_id="DOC001",
                name="Missing Docstring",
                description="Public function missing docstring",
                category=IssueCategory.DOCUMENTATION,
                severity=IssueSeverity.LOW,
                pattern=r'def\s+[a-z]\w+\s*\([^)]*\)\s*(?:->.*)?:\s*\n\s+(?!""")',
                file_types=[FileType.PYTHON],
            ),
            # Testing rules
            ReviewRule(
                rule_id="TEST001",
                name="Assert Without Message",
                description="Assert should include descriptive message",
                category=IssueCategory.TESTING,
                severity=IssueSeverity.INFO,
                pattern=r"assert\s+[^,\n]+(?:$|\n)",
                file_types=[FileType.PYTHON],
            ),
        ]

    def analyze(
        self,
        content: str,
        file_path: str,
        file_type: FileType,
    ) -> list[CodeIssue]:
        """Analyze content for pattern-based issues."""
        issues = []

        for rule in self.rules:
            if not rule.is_enabled:
                continue

            if rule.file_types and file_type not in rule.file_types:
                continue

            if not rule.pattern:
                continue

            try:
                for match in re.finditer(rule.pattern, content, re.MULTILINE | re.IGNORECASE):
                    # Calculate line number
                    line_num = content[: match.start()].count("\n") + 1

                    issues.append(
                        CodeIssue(
                            category=rule.category,
                            severity=rule.severity,
                            rule_id=rule.rule_id,
                            title=rule.name,
                            description=rule.description,
                            location=CodeLocation(
                                file_path=file_path,
                                start_line=line_num,
                            ),
                            documentation_url=rule.documentation_url,
                            is_auto_fixable=bool(rule.auto_fix_template),
                        )
                    )
            except re.error:
                pass

        return issues


# =============================================================================
# Metrics Calculator
# =============================================================================


@dataclass
class MetricsCalculator:
    """Calculates code metrics."""

    def calculate(self, content: str, file_path: str) -> CodeMetrics:
        """Calculate metrics for code content."""
        lines = content.split("\n")

        # Basic line counts
        total_lines = len(lines)
        blank_lines = sum(1 for line in lines if not line.strip())
        comment_lines = self._count_comments(lines, file_path)
        code_lines = total_lines - blank_lines - comment_lines

        # Complexity (simplified)
        cyclomatic = self._calculate_cyclomatic(content)
        cognitive = self._calculate_cognitive(content)

        # Function metrics
        functions = self._extract_functions(content, file_path)
        function_count = len(functions)
        function_lengths = [f["length"] for f in functions]
        avg_length = sum(function_lengths) / max(1, len(function_lengths))
        max_length = max(function_lengths) if function_lengths else 0

        # Class count
        class_count = len(re.findall(r"\bclass\s+\w+", content))

        # Maintainability index (simplified Halstead-based)
        maintainability = self._calculate_maintainability(code_lines, cyclomatic, comment_lines)

        return CodeMetrics(
            file_path=file_path,
            lines_of_code=code_lines,
            lines_of_comments=comment_lines,
            blank_lines=blank_lines,
            cyclomatic_complexity=cyclomatic,
            cognitive_complexity=cognitive,
            maintainability_index=maintainability,
            function_count=function_count,
            class_count=class_count,
            avg_function_length=avg_length,
            max_function_length=max_length,
        )

    def _count_comments(self, lines: list[str], file_path: str) -> int:
        """Count comment lines."""
        count = 0
        in_multiline = False

        for line in lines:
            stripped = line.strip()

            # Python
            if file_path.endswith(".py"):
                if stripped.startswith("#"):
                    count += 1
                elif '"""' in stripped or "'''" in stripped:
                    if stripped.count('"""') % 2 == 1 or stripped.count("'''") % 2 == 1:
                        in_multiline = not in_multiline
                    count += 1
                elif in_multiline:
                    count += 1

            # JavaScript/TypeScript
            elif file_path.endswith((".js", ".ts", ".jsx", ".tsx")):
                if stripped.startswith("//"):
                    count += 1
                elif stripped.startswith("/*"):
                    in_multiline = True
                    count += 1
                elif "*/" in stripped:
                    in_multiline = False
                    count += 1
                elif in_multiline:
                    count += 1

        return count

    def _calculate_cyclomatic(self, content: str) -> float:
        """Calculate cyclomatic complexity."""
        # Count decision points
        decision_keywords = [
            r"\bif\b",
            r"\belif\b",
            r"\belse\b",
            r"\bfor\b",
            r"\bwhile\b",
            r"\btry\b",
            r"\bexcept\b",
            r"\band\b",
            r"\bor\b",
            r"\bcase\b",
        ]

        count = 1  # Base complexity
        for keyword in decision_keywords:
            count += len(re.findall(keyword, content))

        return float(count)

    def _calculate_cognitive(self, content: str) -> float:
        """Calculate cognitive complexity (simplified)."""
        # Simplified: based on nesting and control flow
        nesting_level = 0
        cognitive = 0

        for line in content.split("\n"):
            stripped = line.strip()

            # Track nesting
            indent = len(line) - len(line.lstrip())
            new_nesting = indent // 4  # Assume 4-space indent

            # Add complexity for control structures
            if re.search(r"\b(if|for|while|try)\b", stripped):
                cognitive += 1 + nesting_level

            nesting_level = new_nesting

        return float(cognitive)

    def _calculate_maintainability(
        self,
        loc: int,
        complexity: float,
        comments: int,
    ) -> float:
        """Calculate maintainability index."""
        if loc == 0:
            return 100.0

        import math

        # Simplified MI formula
        volume = loc * math.log2(max(1, loc))
        mi = 171 - 5.2 * math.log(volume) - 0.23 * complexity
        mi += 16.2 * math.log(max(1, comments + 1))

        # Normalize to 0-100
        return max(0, min(100, mi))

    def _extract_functions(
        self,
        content: str,
        file_path: str,
    ) -> list[dict[str, Any]]:
        """Extract function information."""
        functions = []

        # Python functions
        if file_path.endswith(".py"):
            pattern = r"def\s+(\w+)\s*\([^)]*\)[^:]*:"
            for match in re.finditer(pattern, content):
                start = match.start()
                # Find function end (simplified: next def or end)
                next_def = re.search(r"\ndef\s+\w+", content[match.end() :])
                end = match.end() + next_def.start() if next_def else len(content)
                func_content = content[start:end]
                lines = func_content.count("\n")

                functions.append(
                    {
                        "name": match.group(1),
                        "start_line": content[:start].count("\n") + 1,
                        "length": lines,
                    }
                )

        return functions


# =============================================================================
# Quality Scorer
# =============================================================================


@dataclass
class QualityScorer:
    """Calculates quality scores."""

    def calculate(
        self,
        issues: list[CodeIssue],
        metrics: list[CodeMetrics],
    ) -> QualityScore:
        """Calculate quality score from issues and metrics."""
        # Start with perfect score
        security = 100.0
        performance = 100.0
        maintainability = 100.0
        reliability = 100.0
        style = 100.0
        documentation = 100.0

        # Deduct for issues
        severity_penalties = {
            IssueSeverity.CRITICAL: 25,
            IssueSeverity.HIGH: 15,
            IssueSeverity.MEDIUM: 8,
            IssueSeverity.LOW: 3,
            IssueSeverity.INFO: 1,
        }

        for issue in issues:
            penalty = severity_penalties.get(issue.severity, 5)

            if issue.category == IssueCategory.SECURITY:
                security -= penalty
            elif issue.category == IssueCategory.PERFORMANCE:
                performance -= penalty
            elif issue.category in (IssueCategory.MAINTAINABILITY, IssueCategory.COMPLEXITY):
                maintainability -= penalty
            elif issue.category == IssueCategory.RELIABILITY:
                reliability -= penalty
            elif issue.category in (IssueCategory.STYLE, IssueCategory.BEST_PRACTICE):
                style -= penalty
            elif issue.category == IssueCategory.DOCUMENTATION:
                documentation -= penalty

        # Factor in metrics
        if metrics:
            avg_maintainability = sum(m.maintainability_index for m in metrics) / len(metrics)
            maintainability = (maintainability + avg_maintainability) / 2

            avg_complexity = sum(m.cyclomatic_complexity for m in metrics) / len(metrics)
            if avg_complexity > 20:
                maintainability -= 10
            elif avg_complexity > 10:
                maintainability -= 5

        # Clamp scores
        security = max(0, min(100, security))
        performance = max(0, min(100, performance))
        maintainability = max(0, min(100, maintainability))
        reliability = max(0, min(100, reliability))
        style = max(0, min(100, style))
        documentation = max(0, min(100, documentation))

        # Calculate overall
        weights = {
            "security": 0.25,
            "reliability": 0.20,
            "maintainability": 0.20,
            "performance": 0.15,
            "style": 0.10,
            "documentation": 0.10,
        }

        overall = (
            security * weights["security"]
            + reliability * weights["reliability"]
            + maintainability * weights["maintainability"]
            + performance * weights["performance"]
            + style * weights["style"]
            + documentation * weights["documentation"]
        )

        # Determine grade
        if overall >= 90:
            grade = "A"
        elif overall >= 80:
            grade = "B"
        elif overall >= 70:
            grade = "C"
        elif overall >= 60:
            grade = "D"
        else:
            grade = "F"

        return QualityScore(
            overall_score=overall,
            security_score=security,
            performance_score=performance,
            maintainability_score=maintainability,
            reliability_score=reliability,
            style_score=style,
            documentation_score=documentation,
            grade=grade,
        )


# =============================================================================
# Review Engine (Main Interface)
# =============================================================================


@dataclass
class ReviewEngine:
    """Main code review interface."""

    pattern_analyzer: PatternAnalyzer = field(default_factory=PatternAnalyzer)
    metrics_calculator: MetricsCalculator = field(default_factory=MetricsCalculator)
    quality_scorer: QualityScorer = field(default_factory=QualityScorer)
    reviews: dict[str, CodeReview] = field(default_factory=dict)

    def review_file(
        self,
        content: str,
        file_path: str,
    ) -> FileReview:
        """Review a single file."""
        file_type = self._detect_file_type(file_path)

        # Analyze for issues
        issues = self.pattern_analyzer.analyze(content, file_path, file_type)

        # Calculate metrics
        metrics = self.metrics_calculator.calculate(content, file_path)

        return FileReview(
            file_path=file_path,
            file_type=file_type,
            issues=issues,
            metrics=metrics,
        )

    def create_review(
        self,
        files: dict[str, str],
        pull_request_id: str = "",
        commit_sha: str = "",
    ) -> CodeReview:
        """Create a complete code review."""
        file_reviews = []
        all_issues: list[CodeIssue] = []
        all_metrics: list[CodeMetrics] = []

        for file_path, content in files.items():
            file_review = self.review_file(content, file_path)
            file_reviews.append(file_review)
            all_issues.extend(file_review.issues)
            if file_review.metrics:
                all_metrics.append(file_review.metrics)

        # Calculate quality score
        quality_score = self.quality_scorer.calculate(all_issues, all_metrics)

        # Generate summary
        summary = self._generate_summary(file_reviews, quality_score)

        # Determine auto-approval
        auto_approved = quality_score.overall_score >= 80 and not any(
            i.severity == IssueSeverity.CRITICAL for i in all_issues
        )

        review = CodeReview(
            pull_request_id=pull_request_id,
            commit_sha=commit_sha,
            status=ReviewStatus.COMPLETED,
            file_reviews=file_reviews,
            quality_score=quality_score,
            summary=summary,
            auto_approved=auto_approved,
            completed_at=datetime.now(UTC),
        )

        self.reviews[review.review_id] = review
        return review

    def _detect_file_type(self, file_path: str) -> FileType:
        """Detect file type from path."""
        ext_map = {
            ".py": FileType.PYTHON,
            ".js": FileType.JAVASCRIPT,
            ".ts": FileType.TYPESCRIPT,
            ".tsx": FileType.TYPESCRIPT,
            ".jsx": FileType.JAVASCRIPT,
            ".java": FileType.JAVA,
            ".go": FileType.GO,
            ".rs": FileType.RUST,
            ".sql": FileType.SQL,
            ".yaml": FileType.YAML,
            ".yml": FileType.YAML,
            ".json": FileType.JSON,
            ".md": FileType.MARKDOWN,
        }

        for ext, file_type in ext_map.items():
            if file_path.endswith(ext):
                return file_type

        return FileType.OTHER

    def _generate_summary(
        self,
        file_reviews: list[FileReview],
        quality_score: QualityScore,
    ) -> str:
        """Generate review summary."""
        total_issues = sum(len(f.issues) for f in file_reviews)
        critical = sum(
            1 for f in file_reviews for i in f.issues if i.severity == IssueSeverity.CRITICAL
        )
        high = sum(1 for f in file_reviews for i in f.issues if i.severity == IssueSeverity.HIGH)

        lines = [
            "## Code Review Summary",
            "",
            f"**Quality Score:** {quality_score.overall_score:.0f}/100 (Grade: {quality_score.grade})",
            f"**Files Reviewed:** {len(file_reviews)}",
            f"**Total Issues:** {total_issues}",
        ]

        if critical > 0:
            lines.append(f"**Critical Issues:** {critical}")
        if high > 0:
            lines.append(f"**High Priority Issues:** {high}")

        lines.append("")
        lines.append("### Score Breakdown")
        lines.append(f"- Security: {quality_score.security_score:.0f}")
        lines.append(f"- Reliability: {quality_score.reliability_score:.0f}")
        lines.append(f"- Maintainability: {quality_score.maintainability_score:.0f}")
        lines.append(f"- Performance: {quality_score.performance_score:.0f}")

        return "\n".join(lines)

    def add_rule(self, rule: ReviewRule) -> None:
        """Add custom review rule."""
        self.pattern_analyzer.rules.append(rule)


# =============================================================================
# Global Instances
# =============================================================================


review_engine = ReviewEngine()


__all__ = [
    # Enums
    "IssueSeverity",
    "IssueCategory",
    "ReviewStatus",
    "FileType",
    # Models
    "CodeLocation",
    "CodeIssue",
    "CodeMetrics",
    "QualityScore",
    "ReviewComment",
    "FileReview",
    "CodeReview",
    "ReviewRule",
    # Components
    "PatternAnalyzer",
    "MetricsCalculator",
    "QualityScorer",
    "ReviewEngine",
    # Global instances
    "review_engine",
]
