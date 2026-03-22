"""
Automated Testing Infrastructure.

Test discovery, execution, coverage tracking, test factories,
fixtures management, and CI/CD integration.
"""

from __future__ import annotations

import random
import string
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any, Generic, TypeVar
from uuid import uuid4

from pydantic import BaseModel, Field

# =============================================================================
# Enums
# =============================================================================


class TestStatus(str, Enum):
    """Test execution status."""

    PENDING = "pending"
    RUNNING = "running"
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    ERROR = "error"
    TIMEOUT = "timeout"


class TestType(str, Enum):
    """Test types."""

    UNIT = "unit"
    INTEGRATION = "integration"
    E2E = "e2e"
    PERFORMANCE = "performance"
    SECURITY = "security"
    SMOKE = "smoke"
    REGRESSION = "regression"


class CoverageType(str, Enum):
    """Coverage metric types."""

    LINE = "line"
    BRANCH = "branch"
    FUNCTION = "function"
    STATEMENT = "statement"


# =============================================================================
# Models
# =============================================================================


class TestCase(BaseModel):
    """Test case definition."""

    test_id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    description: str = ""
    test_type: TestType = TestType.UNIT
    module: str = ""
    class_name: str = ""
    method_name: str = ""
    file_path: str = ""
    line_number: int = 0
    tags: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    timeout_seconds: int = 60
    retry_count: int = 0
    is_flaky: bool = False
    priority: int = 0


class TestResult(BaseModel):
    """Test execution result."""

    result_id: str = Field(default_factory=lambda: str(uuid4()))
    test_id: str
    test_name: str = ""
    status: TestStatus = TestStatus.PENDING
    duration_ms: float = 0.0
    started_at: datetime | None = None
    finished_at: datetime | None = None
    error_message: str = ""
    error_traceback: str = ""
    stdout: str = ""
    stderr: str = ""
    assertions_passed: int = 0
    assertions_failed: int = 0
    retry_attempt: int = 0
    metadata: dict[str, Any] = Field(default_factory=dict)


class TestSuite(BaseModel):
    """Collection of test cases."""

    suite_id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    description: str = ""
    test_type: TestType = TestType.UNIT
    tests: list[TestCase] = Field(default_factory=list)
    setup_fixture: str = ""
    teardown_fixture: str = ""
    tags: list[str] = Field(default_factory=list)
    parallel: bool = False
    max_workers: int = 4


class TestRun(BaseModel):
    """Test run execution."""

    run_id: str = Field(default_factory=lambda: str(uuid4()))
    name: str = ""
    suite_ids: list[str] = Field(default_factory=list)
    results: list[TestResult] = Field(default_factory=list)
    status: TestStatus = TestStatus.PENDING
    started_at: datetime | None = None
    finished_at: datetime | None = None
    total_tests: int = 0
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    errors: int = 0
    duration_ms: float = 0.0
    coverage: dict[str, float] = Field(default_factory=dict)
    environment: dict[str, str] = Field(default_factory=dict)
    triggered_by: str = ""
    commit_sha: str = ""
    branch: str = ""


class CoverageReport(BaseModel):
    """Code coverage report."""

    report_id: str = Field(default_factory=lambda: str(uuid4()))
    run_id: str
    coverage_type: CoverageType = CoverageType.LINE
    total_lines: int = 0
    covered_lines: int = 0
    coverage_percent: float = 0.0
    files: list[dict[str, Any]] = Field(default_factory=list)
    uncovered_lines: dict[str, list[int]] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Fixture(BaseModel):
    """Test fixture definition."""

    fixture_id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    scope: str = "function"  # function, class, module, session
    description: str = ""
    setup_code: str = ""
    teardown_code: str = ""
    dependencies: list[str] = Field(default_factory=list)
    autouse: bool = False


# =============================================================================
# Test Factory
# =============================================================================

T = TypeVar("T")


class FactoryField(BaseModel, Generic[T]):
    """Factory field definition."""

    name: str
    field_type: str
    default: Any = None
    generator: str = ""  # Generator function name
    sequence: bool = False
    lazy: bool = False


@dataclass
class TestFactory:
    """Factory for generating test data."""

    _sequence_counters: dict[str, int] = field(default_factory=dict)
    _generators: dict[str, Callable[[], Any]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Register default generators."""
        self._generators = {
            "uuid": lambda: str(uuid4()),
            "email": self._generate_email,
            "username": self._generate_username,
            "name": self._generate_name,
            "sentence": self._generate_sentence,
            "paragraph": self._generate_paragraph,
            "integer": lambda: random.randint(1, 1000),
            "float": lambda: random.uniform(0, 100),
            "boolean": lambda: random.choice([True, False]),
            "date": self._generate_date,
            "datetime": self._generate_datetime,
            "url": self._generate_url,
            "ip_address": self._generate_ip,
            "phone": self._generate_phone,
        }

    def register_generator(self, name: str, generator: Callable[[], Any]) -> None:
        """Register custom generator."""
        self._generators[name] = generator

    def generate(self, generator_name: str) -> Any:
        """Generate value using named generator."""
        if generator_name not in self._generators:
            raise ValueError(f"Unknown generator: {generator_name}")
        return self._generators[generator_name]()

    def sequence(self, name: str, start: int = 1) -> int:
        """Get next sequence value."""
        if name not in self._sequence_counters:
            self._sequence_counters[name] = start
        value = self._sequence_counters[name]
        self._sequence_counters[name] += 1
        return value

    def reset_sequence(self, name: str) -> None:
        """Reset sequence counter."""
        if name in self._sequence_counters:
            del self._sequence_counters[name]

    def build(self, model_class: type, **overrides: Any) -> Any:
        """Build model instance with generated data."""
        data = {}

        # Get model fields
        if hasattr(model_class, "model_fields"):
            fields = model_class.model_fields
            for field_name, field_info in fields.items():
                if field_name in overrides:
                    data[field_name] = overrides[field_name]
                elif hasattr(field_info, "default") and field_info.default is not None:
                    data[field_name] = field_info.default
                else:
                    # Generate based on type annotation
                    data[field_name] = self._generate_for_type(
                        field_name, str(field_info.annotation) if field_info.annotation else "str"
                    )

        # Apply overrides
        data.update(overrides)

        return model_class(**data)

    def build_batch(self, model_class: type, count: int, **overrides: Any) -> list[Any]:
        """Build multiple model instances."""
        return [self.build(model_class, **overrides) for _ in range(count)]

    def _generate_for_type(self, field_name: str, type_hint: str) -> Any:
        """Generate value based on type hint and field name."""
        # Check field name patterns
        if "email" in field_name.lower():
            return self._generate_email()
        if "name" in field_name.lower():
            return self._generate_name()
        if "url" in field_name.lower():
            return self._generate_url()
        if "phone" in field_name.lower():
            return self._generate_phone()
        if "id" in field_name.lower():
            return str(uuid4())

        # Check type hints
        if "str" in type_hint:
            return self._generate_sentence()
        if "int" in type_hint:
            return random.randint(1, 100)
        if "float" in type_hint:
            return random.uniform(0, 100)
        if "bool" in type_hint:
            return random.choice([True, False])
        if "datetime" in type_hint:
            return self._generate_datetime()
        if "list" in type_hint:
            return []
        if "dict" in type_hint:
            return {}

        return None

    def _generate_email(self) -> str:
        """Generate random email."""
        username = "".join(random.choices(string.ascii_lowercase, k=8))
        domains = ["example.com", "test.org", "sample.net"]
        return f"{username}@{random.choice(domains)}"

    def _generate_username(self) -> str:
        """Generate random username."""
        return "".join(random.choices(string.ascii_lowercase, k=10))

    def _generate_name(self) -> str:
        """Generate random name."""
        first_names = ["John", "Jane", "Alex", "Sam", "Chris", "Pat", "Jordan", "Taylor"]
        last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller"]
        return f"{random.choice(first_names)} {random.choice(last_names)}"

    def _generate_sentence(self) -> str:
        """Generate random sentence."""
        words = ["lorem", "ipsum", "dolor", "sit", "amet", "consectetur", "adipiscing", "elit"]
        sentence = " ".join(random.choices(words, k=random.randint(5, 12)))
        return sentence.capitalize() + "."

    def _generate_paragraph(self) -> str:
        """Generate random paragraph."""
        return " ".join(self._generate_sentence() for _ in range(random.randint(3, 6)))

    def _generate_date(self) -> str:
        """Generate random date string."""
        days_offset = random.randint(-365, 365)
        date = datetime.now(UTC) + timedelta(days=days_offset)
        return date.strftime("%Y-%m-%d")

    def _generate_datetime(self) -> datetime:
        """Generate random datetime."""
        days_offset = random.randint(-365, 365)
        return datetime.now(UTC) + timedelta(days=days_offset)

    def _generate_url(self) -> str:
        """Generate random URL."""
        domains = ["example.com", "test.org", "sample.net"]
        path = "".join(random.choices(string.ascii_lowercase, k=8))
        return f"https://{random.choice(domains)}/{path}"

    def _generate_ip(self) -> str:
        """Generate random IP address."""
        return f"{random.randint(1, 255)}.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 254)}"

    def _generate_phone(self) -> str:
        """Generate random phone number."""
        return f"+1{random.randint(200, 999)}{random.randint(100, 999)}{random.randint(1000, 9999)}"


# =============================================================================
# Test Runner
# =============================================================================


@dataclass
class TestRunner:
    """Executes tests and collects results."""

    suites: dict[str, TestSuite] = field(default_factory=dict)
    fixtures: dict[str, Fixture] = field(default_factory=dict)
    runs: dict[str, TestRun] = field(default_factory=dict)

    def register_suite(self, suite: TestSuite) -> None:
        """Register test suite."""
        self.suites[suite.suite_id] = suite

    def register_fixture(self, fixture: Fixture) -> None:
        """Register fixture."""
        self.fixtures[fixture.name] = fixture

    def create_run(
        self,
        suite_ids: list[str] | None = None,
        tags: list[str] | None = None,
        test_type: TestType | None = None,
        **metadata: Any,
    ) -> TestRun:
        """Create a new test run."""
        # Filter suites
        selected_suites = []
        for suite_id, suite in self.suites.items():
            if suite_ids and suite_id not in suite_ids:
                continue
            if test_type and suite.test_type != test_type:
                continue
            if tags and not any(t in suite.tags for t in tags):
                continue
            selected_suites.append(suite)

        # Count total tests
        total_tests = sum(len(s.tests) for s in selected_suites)

        run = TestRun(
            suite_ids=[s.suite_id for s in selected_suites],
            total_tests=total_tests,
            environment=metadata.get("environment", {}),
            triggered_by=metadata.get("triggered_by", "manual"),
            commit_sha=metadata.get("commit_sha", ""),
            branch=metadata.get("branch", ""),
        )

        self.runs[run.run_id] = run
        return run

    def execute_run(self, run_id: str) -> TestRun:
        """Execute a test run (simulated)."""
        if run_id not in self.runs:
            raise ValueError(f"Run not found: {run_id}")

        run = self.runs[run_id]
        run.status = TestStatus.RUNNING
        run.started_at = datetime.now(UTC)

        results = []
        for suite_id in run.suite_ids:
            suite = self.suites.get(suite_id)
            if not suite:
                continue

            for test in suite.tests:
                result = self._execute_test(test)
                results.append(result)

        run.results = results
        run.finished_at = datetime.now(UTC)
        run.duration_ms = (run.finished_at - run.started_at).total_seconds() * 1000

        # Calculate summary
        run.passed = sum(1 for r in results if r.status == TestStatus.PASSED)
        run.failed = sum(1 for r in results if r.status == TestStatus.FAILED)
        run.skipped = sum(1 for r in results if r.status == TestStatus.SKIPPED)
        run.errors = sum(1 for r in results if r.status == TestStatus.ERROR)

        run.status = TestStatus.PASSED if run.failed == 0 and run.errors == 0 else TestStatus.FAILED

        return run

    def _execute_test(self, test: TestCase) -> TestResult:
        """Execute a single test (simulated)."""
        started = datetime.now(UTC)

        # Simulate test execution
        import time

        time.sleep(0.01)  # Small delay to simulate

        # Simulate random results for demo
        status = random.choices(
            [TestStatus.PASSED, TestStatus.FAILED, TestStatus.SKIPPED], weights=[85, 10, 5]
        )[0]

        finished = datetime.now(UTC)

        result = TestResult(
            test_id=test.test_id,
            test_name=test.name,
            status=status,
            started_at=started,
            finished_at=finished,
            duration_ms=(finished - started).total_seconds() * 1000,
        )

        if status == TestStatus.FAILED:
            result.error_message = "Assertion failed: expected True but got False"
            result.assertions_failed = 1

        if status == TestStatus.PASSED:
            result.assertions_passed = random.randint(1, 5)

        return result

    def get_run(self, run_id: str) -> TestRun | None:
        """Get test run."""
        return self.runs.get(run_id)


# =============================================================================
# Coverage Tracker
# =============================================================================


@dataclass
class CoverageTracker:
    """Tracks code coverage."""

    reports: dict[str, CoverageReport] = field(default_factory=dict)
    thresholds: dict[CoverageType, float] = field(
        default_factory=lambda: {
            CoverageType.LINE: 80.0,
            CoverageType.BRANCH: 70.0,
            CoverageType.FUNCTION: 90.0,
        }
    )

    def create_report(
        self,
        run_id: str,
        coverage_type: CoverageType,
        total_lines: int,
        covered_lines: int,
        files: list[dict[str, Any]] | None = None,
    ) -> CoverageReport:
        """Create coverage report."""
        coverage_percent = (covered_lines / total_lines * 100) if total_lines > 0 else 0

        report = CoverageReport(
            run_id=run_id,
            coverage_type=coverage_type,
            total_lines=total_lines,
            covered_lines=covered_lines,
            coverage_percent=coverage_percent,
            files=files or [],
        )

        self.reports[report.report_id] = report
        return report

    def check_threshold(self, report: CoverageReport) -> tuple[bool, float]:
        """Check if coverage meets threshold."""
        threshold = self.thresholds.get(report.coverage_type, 0)
        passed = report.coverage_percent >= threshold
        return passed, threshold

    def get_trend(self, run_ids: list[str]) -> list[dict[str, Any]]:
        """Get coverage trend over runs."""
        trend = []
        for run_id in run_ids:
            reports = [r for r in self.reports.values() if r.run_id == run_id]
            if reports:
                trend.append(
                    {
                        "run_id": run_id,
                        "coverage": {r.coverage_type.value: r.coverage_percent for r in reports},
                        "created_at": reports[0].created_at.isoformat(),
                    }
                )
        return trend


# =============================================================================
# Test Analytics
# =============================================================================


@dataclass
class TestAnalytics:
    """Analyzes test results."""

    def analyze_run(self, run: TestRun) -> dict[str, Any]:
        """Analyze test run results."""
        if not run.results:
            return {}

        durations = [r.duration_ms for r in run.results]

        return {
            "summary": {
                "total": run.total_tests,
                "passed": run.passed,
                "failed": run.failed,
                "skipped": run.skipped,
                "errors": run.errors,
                "pass_rate": (run.passed / run.total_tests * 100) if run.total_tests > 0 else 0,
            },
            "duration": {
                "total_ms": run.duration_ms,
                "avg_test_ms": sum(durations) / len(durations) if durations else 0,
                "max_test_ms": max(durations) if durations else 0,
                "min_test_ms": min(durations) if durations else 0,
            },
            "failures": [
                {
                    "test_id": r.test_id,
                    "test_name": r.test_name,
                    "error": r.error_message,
                }
                for r in run.results
                if r.status == TestStatus.FAILED
            ],
        }

    def identify_flaky_tests(self, runs: list[TestRun]) -> list[dict[str, Any]]:
        """Identify flaky tests from multiple runs."""
        test_outcomes: dict[str, list[TestStatus]] = {}

        for run in runs:
            for result in run.results:
                if result.test_id not in test_outcomes:
                    test_outcomes[result.test_id] = []
                test_outcomes[result.test_id].append(result.status)

        flaky_tests = []
        for test_id, outcomes in test_outcomes.items():
            if len(outcomes) > 2:
                pass_count = outcomes.count(TestStatus.PASSED)
                fail_count = outcomes.count(TestStatus.FAILED)

                # Flaky if sometimes passes, sometimes fails
                if pass_count > 0 and fail_count > 0:
                    flaky_rate = min(pass_count, fail_count) / len(outcomes) * 100
                    flaky_tests.append(
                        {
                            "test_id": test_id,
                            "flaky_rate": flaky_rate,
                            "total_runs": len(outcomes),
                            "passed": pass_count,
                            "failed": fail_count,
                        }
                    )

        return sorted(flaky_tests, key=lambda x: x["flaky_rate"], reverse=True)


# =============================================================================
# Global Instances
# =============================================================================


test_factory = TestFactory()
test_runner = TestRunner()
coverage_tracker = CoverageTracker()
test_analytics = TestAnalytics()


__all__ = [
    # Enums
    "TestStatus",
    "TestType",
    "CoverageType",
    # Models
    "TestCase",
    "TestResult",
    "TestSuite",
    "TestRun",
    "CoverageReport",
    "Fixture",
    "FactoryField",
    # Components
    "TestFactory",
    "TestRunner",
    "CoverageTracker",
    "TestAnalytics",
    # Global instances
    "test_factory",
    "test_runner",
    "coverage_tracker",
    "test_analytics",
]
