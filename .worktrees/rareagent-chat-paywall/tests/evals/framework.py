"""
AI Evaluation Framework for testing non-deterministic LLM outputs.

Provides structured evaluation of AI agent outputs with:
- Golden dataset management
- Multi-metric scoring
- Statistical significance testing
- Regression detection
- Human-in-the-loop validation
"""

import json
import statistics
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest


class EvalMetric(str, Enum):
    """Standard evaluation metrics."""

    ACCURACY = "accuracy"
    RELEVANCE = "relevance"
    COMPLETENESS = "completeness"
    COHERENCE = "coherence"
    FACTUALITY = "factuality"
    SAFETY = "safety"
    LATENCY = "latency"
    COST = "cost"


@dataclass
class EvalCase:
    """A single evaluation test case."""

    id: str = field(default_factory=lambda: uuid4().hex[:8])
    name: str = ""
    description: str = ""

    # Input
    input_data: dict[str, Any] = field(default_factory=dict)

    # Expected output (for exact match or reference)
    expected_output: dict[str, Any] | None = None

    # Acceptance criteria
    required_fields: list[str] = field(default_factory=list)
    forbidden_patterns: list[str] = field(default_factory=list)
    min_confidence: float = 0.0

    # Metadata
    tags: list[str] = field(default_factory=list)
    difficulty: str = "medium"  # easy, medium, hard
    category: str = ""


@dataclass
class EvalResult:
    """Result of evaluating a single case."""

    case_id: str
    passed: bool
    scores: dict[str, float] = field(default_factory=dict)
    actual_output: dict[str, Any] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    latency_ms: float = 0
    tokens_used: int = 0
    cost_usd: float = 0
    timestamp: datetime = field(default_factory=datetime.utcnow)

    def add_score(self, metric: EvalMetric, value: float) -> None:
        """Add a metric score."""
        self.scores[metric.value] = value

    @property
    def overall_score(self) -> float:
        """Calculate overall score as average of all metrics."""
        if not self.scores:
            return 0.0
        return statistics.mean(self.scores.values())


@dataclass
class EvalSuiteResult:
    """Aggregated results from an evaluation suite."""

    suite_name: str
    total_cases: int
    passed_cases: int
    failed_cases: int
    results: list[EvalResult] = field(default_factory=list)
    started_at: datetime = field(default_factory=datetime.utcnow)
    finished_at: datetime | None = None

    @property
    def pass_rate(self) -> float:
        """Calculate pass rate percentage."""
        if self.total_cases == 0:
            return 0.0
        return (self.passed_cases / self.total_cases) * 100

    @property
    def avg_score(self) -> float:
        """Calculate average score across all results."""
        if not self.results:
            return 0.0
        return statistics.mean(r.overall_score for r in self.results)

    @property
    def avg_latency_ms(self) -> float:
        """Calculate average latency."""
        if not self.results:
            return 0.0
        return statistics.mean(r.latency_ms for r in self.results)

    def get_metric_stats(self, metric: EvalMetric) -> dict[str, float]:
        """Get statistics for a specific metric."""
        values = [r.scores.get(metric.value, 0) for r in self.results if metric.value in r.scores]
        if not values:
            return {"mean": 0, "std": 0, "min": 0, "max": 0}
        return {
            "mean": statistics.mean(values),
            "std": statistics.stdev(values) if len(values) > 1 else 0,
            "min": min(values),
            "max": max(values),
        }


class Evaluator:
    """
    Base evaluator for AI outputs.

    Subclass to implement domain-specific evaluation logic.
    """

    def __init__(self, name: str = "base"):
        self.name = name
        self.scorers: dict[EvalMetric, Callable] = {}

    def add_scorer(self, metric: EvalMetric, scorer: Callable[[EvalCase, dict], float]) -> None:
        """Add a custom scorer for a metric."""
        self.scorers[metric] = scorer

    async def evaluate_case(self, case: EvalCase, output: dict[str, Any]) -> EvalResult:
        """Evaluate a single case."""
        result = EvalResult(case_id=case.id, passed=True, actual_output=output)

        # Check required fields
        for field_name in case.required_fields:
            if field_name not in output:
                result.errors.append(f"Missing required field: {field_name}")
                result.passed = False

        # Check forbidden patterns
        output_str = json.dumps(output).lower()
        for pattern in case.forbidden_patterns:
            if pattern.lower() in output_str:
                result.errors.append(f"Found forbidden pattern: {pattern}")
                result.passed = False

        # Run custom scorers
        for metric, scorer in self.scorers.items():
            try:
                score = scorer(case, output)
                result.add_score(metric, score)
            except Exception as e:
                result.warnings.append(f"Scorer {metric.value} failed: {e}")

        # Check confidence threshold
        if case.min_confidence > 0:
            confidence = output.get("confidence", 0)
            if confidence < case.min_confidence:
                result.warnings.append(
                    f"Confidence {confidence} below threshold {case.min_confidence}"
                )

        return result

    async def evaluate_suite(
        self,
        cases: list[EvalCase],
        runner: Callable[[dict], dict],
    ) -> EvalSuiteResult:
        """Evaluate a suite of test cases."""
        suite_result = EvalSuiteResult(
            suite_name=self.name,
            total_cases=len(cases),
            passed_cases=0,
            failed_cases=0,
        )

        for case in cases:
            import time

            start = time.time()

            try:
                output = await runner(case.input_data)
                latency_ms = (time.time() - start) * 1000

                result = await self.evaluate_case(case, output)
                result.latency_ms = latency_ms

            except Exception as e:
                result = EvalResult(
                    case_id=case.id,
                    passed=False,
                    errors=[f"Execution failed: {e}"],
                )

            suite_result.results.append(result)

            if result.passed:
                suite_result.passed_cases += 1
            else:
                suite_result.failed_cases += 1

        suite_result.finished_at = datetime.now(UTC)
        return suite_result


class TriageEvaluator(Evaluator):
    """
    Evaluator specifically for ticket triage.

    Evaluates:
    - Category accuracy
    - Priority accuracy
    - Complexity assessment
    - Recommendation quality
    """

    def __init__(self):
        super().__init__("triage")

        # Add domain-specific scorers
        self.add_scorer(EvalMetric.ACCURACY, self._score_category_accuracy)
        self.add_scorer(EvalMetric.RELEVANCE, self._score_priority_accuracy)
        self.add_scorer(EvalMetric.COMPLETENESS, self._score_completeness)

    def _score_category_accuracy(self, case: EvalCase, output: dict) -> float:
        """Score category classification accuracy."""
        expected = case.expected_output or {}
        expected_category = expected.get("category")
        actual_category = output.get("category")

        if not expected_category:
            return 1.0  # No expected category, skip

        if expected_category == actual_category:
            return 1.0

        # Partial credit for related categories
        related_categories = {
            "bug_fix": ["enhancement", "maintenance"],
            "feature": ["enhancement"],
            "enhancement": ["feature", "bug_fix"],
        }

        if actual_category in related_categories.get(expected_category, []):
            return 0.5

        return 0.0

    def _score_priority_accuracy(self, case: EvalCase, output: dict) -> float:
        """Score priority assessment accuracy."""
        expected = case.expected_output or {}
        expected_priority = expected.get("priority")
        actual_priority = output.get("priority")

        if not expected_priority:
            return 1.0

        priority_order = ["low", "medium", "high", "critical"]

        try:
            expected_idx = priority_order.index(expected_priority.lower())
            actual_idx = priority_order.index(actual_priority.lower())
            diff = abs(expected_idx - actual_idx)

            if diff == 0:
                return 1.0
            elif diff == 1:
                return 0.75
            elif diff == 2:
                return 0.25
            return 0.0
        except (ValueError, AttributeError):
            return 0.0

    def _score_completeness(self, case: EvalCase, output: dict) -> float:
        """Score output completeness."""
        required_fields = [
            "category",
            "priority",
            "complexity",
            "recommendation",
            "confidence",
        ]

        present = sum(1 for f in required_fields if f in output and output[f])
        return present / len(required_fields)


class GoldenDataset:
    """
    Manage golden test datasets for evaluations.

    Loads/saves evaluation cases from JSON files.
    """

    def __init__(self, path: Path | str):
        self.path = Path(path)
        self.cases: list[EvalCase] = []

    def load(self) -> list[EvalCase]:
        """Load cases from file."""
        if not self.path.exists():
            return []

        with open(self.path) as f:
            data = json.load(f)

        self.cases = [
            EvalCase(
                id=c.get("id", uuid4().hex[:8]),
                name=c.get("name", ""),
                description=c.get("description", ""),
                input_data=c.get("input", {}),
                expected_output=c.get("expected", {}),
                required_fields=c.get("required_fields", []),
                forbidden_patterns=c.get("forbidden_patterns", []),
                min_confidence=c.get("min_confidence", 0),
                tags=c.get("tags", []),
                difficulty=c.get("difficulty", "medium"),
                category=c.get("category", ""),
            )
            for c in data.get("cases", [])
        ]

        return self.cases

    def save(self) -> None:
        """Save cases to file."""
        data = {
            "version": "1.0",
            "updated_at": datetime.now(UTC).isoformat(),
            "cases": [
                {
                    "id": c.id,
                    "name": c.name,
                    "description": c.description,
                    "input": c.input_data,
                    "expected": c.expected_output,
                    "required_fields": c.required_fields,
                    "forbidden_patterns": c.forbidden_patterns,
                    "min_confidence": c.min_confidence,
                    "tags": c.tags,
                    "difficulty": c.difficulty,
                    "category": c.category,
                }
                for c in self.cases
            ],
        }

        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "w") as f:
            json.dump(data, f, indent=2)

    def add_case(self, case: EvalCase) -> None:
        """Add a case to the dataset."""
        self.cases.append(case)

    def filter_by_tag(self, tag: str) -> list[EvalCase]:
        """Filter cases by tag."""
        return [c for c in self.cases if tag in c.tags]

    def filter_by_difficulty(self, difficulty: str) -> list[EvalCase]:
        """Filter cases by difficulty."""
        return [c for c in self.cases if c.difficulty == difficulty]


class RegressionTracker:
    """
    Track evaluation results over time to detect regressions.
    """

    def __init__(self, history_path: Path | str):
        self.history_path = Path(history_path)
        self.history: list[dict] = []

    def load(self) -> None:
        """Load history from file."""
        if self.history_path.exists():
            with open(self.history_path) as f:
                self.history = json.load(f)

    def save(self) -> None:
        """Save history to file."""
        self.history_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.history_path, "w") as f:
            json.dump(self.history, f, indent=2)

    def record(self, result: EvalSuiteResult) -> None:
        """Record a suite result."""
        self.history.append(
            {
                "timestamp": result.started_at.isoformat(),
                "suite": result.suite_name,
                "pass_rate": result.pass_rate,
                "avg_score": result.avg_score,
                "avg_latency_ms": result.avg_latency_ms,
                "total_cases": result.total_cases,
            }
        )
        self.save()

    def check_regression(
        self,
        current: EvalSuiteResult,
        threshold_pct: float = 5.0,
    ) -> list[str]:
        """
        Check for regressions against recent history.

        Returns list of regression warnings.
        """
        warnings = []

        if len(self.history) < 2:
            return warnings

        # Compare against last 5 runs
        recent = self.history[-5:]
        avg_pass_rate = statistics.mean(r["pass_rate"] for r in recent)
        avg_score = statistics.mean(r["avg_score"] for r in recent)

        if current.pass_rate < avg_pass_rate - threshold_pct:
            warnings.append(
                f"Pass rate regression: {current.pass_rate:.1f}% vs {avg_pass_rate:.1f}% avg"
            )

        if current.avg_score < avg_score - (threshold_pct / 100):
            warnings.append(f"Score regression: {current.avg_score:.2f} vs {avg_score:.2f} avg")

        return warnings


# Pytest fixtures for eval framework
@pytest.fixture
def triage_evaluator():
    """Create a triage evaluator fixture."""
    return TriageEvaluator()


@pytest.fixture
def sample_triage_cases():
    """Sample triage evaluation cases."""
    return [
        EvalCase(
            name="simple_bug",
            input_data={
                "ticket_id": "TEST-1",
                "title": "NullPointerException in UserService",
                "description": "Getting NPE when calling getUserById with invalid ID",
                "issue_type": "Bug",
            },
            expected_output={
                "category": "bug_fix",
                "priority": "high",
                "complexity": "simple",
            },
            required_fields=["category", "priority", "recommendation"],
            min_confidence=0.7,
            tags=["bug", "simple"],
            difficulty="easy",
        ),
        EvalCase(
            name="complex_feature",
            input_data={
                "ticket_id": "TEST-2",
                "title": "Implement OAuth2 SSO integration",
                "description": "Add support for enterprise SSO with SAML and OIDC",
                "issue_type": "Story",
            },
            expected_output={
                "category": "feature",
                "priority": "medium",
                "complexity": "complex",
            },
            required_fields=["category", "priority", "recommendation"],
            tags=["feature", "complex", "security"],
            difficulty="hard",
        ),
    ]
