# SPDX-License-Identifier: MIT
"""
Test Scenario Generator

AI-powered generation of test scenarios from tickets.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID, uuid4


class TestType(str, Enum):
    """Types of tests."""

    UNIT = "unit"
    INTEGRATION = "integration"
    E2E = "e2e"
    SMOKE = "smoke"
    REGRESSION = "regression"
    PERFORMANCE = "performance"
    SECURITY = "security"
    ACCESSIBILITY = "accessibility"


class TestPriority(str, Enum):
    """Test priority levels."""

    CRITICAL = "critical"  # Must pass for release
    HIGH = "high"  # Important functionality
    MEDIUM = "medium"  # Standard coverage
    LOW = "low"  # Nice to have


class TestStatus(str, Enum):
    """Test case status."""

    DRAFT = "draft"
    READY = "ready"
    NEEDS_REVIEW = "needs_review"
    APPROVED = "approved"
    AUTOMATED = "automated"


@dataclass
class TestStep:
    """A step in a test case."""

    order: int
    action: str
    expected_result: str
    test_data: dict[str, Any] = field(default_factory=dict)
    notes: str | None = None


@dataclass
class TestCase:
    """A single test case."""

    id: UUID
    name: str
    description: str
    test_type: TestType
    priority: TestPriority
    status: TestStatus = TestStatus.DRAFT

    # Test content
    preconditions: list[str] = field(default_factory=list)
    steps: list[TestStep] = field(default_factory=list)
    postconditions: list[str] = field(default_factory=list)

    # Test data
    test_data: dict[str, Any] = field(default_factory=dict)
    data_variations: list[dict[str, Any]] = field(default_factory=list)

    # Metadata
    tags: list[str] = field(default_factory=list)
    component: str | None = None
    estimated_duration: int | None = None  # seconds

    # Source
    source_ticket_id: str | None = None
    source_requirement: str | None = None

    # Automation
    automation_status: str = "not_automated"
    automation_script: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": str(self.id),
            "name": self.name,
            "description": self.description,
            "test_type": self.test_type.value,
            "priority": self.priority.value,
            "status": self.status.value,
            "preconditions": self.preconditions,
            "steps": [
                {
                    "order": s.order,
                    "action": s.action,
                    "expected_result": s.expected_result,
                    "test_data": s.test_data,
                }
                for s in self.steps
            ],
            "postconditions": self.postconditions,
            "tags": self.tags,
            "source_ticket_id": self.source_ticket_id,
        }


@dataclass
class TestScenario:
    """A test scenario grouping related test cases."""

    id: UUID
    name: str
    description: str

    # Test cases
    test_cases: list[TestCase] = field(default_factory=list)

    # Coverage
    requirements_covered: list[str] = field(default_factory=list)
    acceptance_criteria_covered: list[str] = field(default_factory=list)

    # Metadata
    tags: list[str] = field(default_factory=list)
    priority: TestPriority = TestPriority.MEDIUM

    # Source
    source_ticket_id: str | None = None

    @property
    def total_test_cases(self) -> int:
        """Get total test case count."""
        return len(self.test_cases)

    @property
    def automated_count(self) -> int:
        """Get automated test case count."""
        return sum(1 for tc in self.test_cases if tc.automation_status == "automated")


@dataclass
class TestSuite:
    """A collection of test scenarios."""

    id: UUID
    name: str
    description: str

    # Scenarios
    scenarios: list[TestScenario] = field(default_factory=list)

    # Configuration
    test_types: list[TestType] = field(default_factory=list)
    target_coverage: float = 80.0

    # Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    version: str = "1.0"

    # Statistics
    @property
    def total_scenarios(self) -> int:
        """Get total scenario count."""
        return len(self.scenarios)

    @property
    def total_test_cases(self) -> int:
        """Get total test case count."""
        return sum(s.total_test_cases for s in self.scenarios)


@dataclass
class Ticket:
    """Input ticket for test generation."""

    id: str
    title: str
    description: str
    issue_type: str = "story"
    priority: str = "medium"

    # Requirements
    acceptance_criteria: list[str] = field(default_factory=list)
    requirements: list[str] = field(default_factory=list)

    # Context
    component: str | None = None
    affected_areas: list[str] = field(default_factory=list)
    labels: list[str] = field(default_factory=list)


@dataclass
class GeneratorConfig:
    """Configuration for test generation."""

    # Test types to generate
    generate_unit_tests: bool = True
    generate_integration_tests: bool = True
    generate_e2e_tests: bool = True
    generate_accessibility_tests: bool = True
    generate_security_tests: bool = False
    generate_performance_tests: bool = False

    # Generation options
    include_negative_cases: bool = True
    include_boundary_cases: bool = True
    include_edge_cases: bool = True
    include_error_cases: bool = True

    # Data generation
    generate_test_data: bool = True
    data_variations_count: int = 3

    # Output
    framework: str = "pytest"  # pytest, jest, playwright, cypress
    language: str = "python"  # python, typescript, javascript

    # Coverage
    target_coverage: float = 80.0
    min_tests_per_acceptance_criteria: int = 2


@dataclass
class GenerationResult:
    """Result of test generation."""

    ticket_id: str
    success: bool

    # Generated content
    test_suite: TestSuite | None = None

    # Statistics
    total_scenarios: int = 0
    total_test_cases: int = 0
    by_type: dict[str, int] = field(default_factory=dict)
    by_priority: dict[str, int] = field(default_factory=dict)

    # Coverage
    acceptance_criteria_coverage: float = 0.0
    requirement_coverage: float = 0.0

    # Warnings
    warnings: list[str] = field(default_factory=list)


class TestGenerator:
    """
    AI-powered test scenario generator.

    Features:
    - Generates comprehensive test scenarios from tickets
    - Supports multiple test types (unit, integration, E2E)
    - Creates positive, negative, and edge cases
    - Generates test data
    - Outputs to various frameworks
    """

    def __init__(self, config: GeneratorConfig | None = None) -> None:
        self.config = config or GeneratorConfig()

        # Patterns for parsing requirements
        self._action_patterns = [
            r"user (?:can|should|must|is able to) (.+)",
            r"system (?:should|must|shall) (.+)",
            r"when (.+), (?:then|the system) (.+)",
            r"(?:given|if) (.+), (.+)",
        ]

        self._keyword_to_test_type = {
            "api": TestType.INTEGRATION,
            "endpoint": TestType.INTEGRATION,
            "database": TestType.INTEGRATION,
            "ui": TestType.E2E,
            "click": TestType.E2E,
            "display": TestType.E2E,
            "navigate": TestType.E2E,
            "validation": TestType.UNIT,
            "calculate": TestType.UNIT,
            "format": TestType.UNIT,
            "security": TestType.SECURITY,
            "auth": TestType.SECURITY,
            "performance": TestType.PERFORMANCE,
            "load": TestType.PERFORMANCE,
            "accessibility": TestType.ACCESSIBILITY,
            "a11y": TestType.ACCESSIBILITY,
        }

    async def generate(self, ticket: Ticket) -> GenerationResult:
        """Generate test scenarios from a ticket."""
        result = GenerationResult(
            ticket_id=ticket.id,
            success=False,
        )

        try:
            # Create test suite
            suite = TestSuite(
                id=uuid4(),
                name=f"Tests for {ticket.id}: {ticket.title}",
                description=f"Generated test suite for ticket {ticket.id}",
            )

            # Generate scenarios from acceptance criteria
            for i, criterion in enumerate(ticket.acceptance_criteria):
                scenario = await self._generate_scenario_from_criterion(
                    criterion,
                    ticket,
                    i + 1,
                )
                suite.scenarios.append(scenario)
                result.total_scenarios += 1
                result.total_test_cases += scenario.total_test_cases

            # Generate scenarios from description if no AC
            if not ticket.acceptance_criteria:
                scenarios = await self._generate_scenarios_from_description(ticket)
                suite.scenarios.extend(scenarios)
                result.total_scenarios += len(scenarios)
                result.total_test_cases += sum(s.total_test_cases for s in scenarios)

            # Generate additional test types
            if self.config.generate_security_tests:
                security_scenarios = await self._generate_security_tests(ticket)
                suite.scenarios.extend(security_scenarios)
                result.total_test_cases += sum(s.total_test_cases for s in security_scenarios)

            if self.config.generate_accessibility_tests:
                a11y_scenarios = await self._generate_accessibility_tests(ticket)
                suite.scenarios.extend(a11y_scenarios)
                result.total_test_cases += sum(s.total_test_cases for s in a11y_scenarios)

            # Calculate statistics
            result.test_suite = suite
            result.success = True
            result = self._calculate_statistics(result, ticket)

        except Exception as e:
            result.warnings.append(f"Generation error: {str(e)}")

        return result

    async def generate_batch(
        self,
        tickets: list[Ticket],
    ) -> list[GenerationResult]:
        """Generate tests for multiple tickets."""
        results = []
        for ticket in tickets:
            result = await self.generate(ticket)
            results.append(result)
        return results

    async def _generate_scenario_from_criterion(
        self,
        criterion: str,
        ticket: Ticket,
        index: int,
    ) -> TestScenario:
        """Generate test scenario from acceptance criterion."""
        scenario = TestScenario(
            id=uuid4(),
            name=f"AC{index}: {criterion[:50]}...",
            description=criterion,
            source_ticket_id=ticket.id,
            acceptance_criteria_covered=[criterion],
        )

        # Determine test type from criterion content
        test_type = self._infer_test_type(criterion)

        # Generate positive test case
        positive_case = self._create_positive_test_case(criterion, test_type, ticket)
        scenario.test_cases.append(positive_case)

        # Generate negative test cases
        if self.config.include_negative_cases:
            negative_cases = self._create_negative_test_cases(criterion, test_type, ticket)
            scenario.test_cases.extend(negative_cases)

        # Generate boundary test cases
        if self.config.include_boundary_cases:
            boundary_cases = self._create_boundary_test_cases(criterion, test_type, ticket)
            scenario.test_cases.extend(boundary_cases)

        # Generate edge cases
        if self.config.include_edge_cases:
            edge_cases = self._create_edge_test_cases(criterion, test_type, ticket)
            scenario.test_cases.extend(edge_cases)

        # Generate error handling cases
        if self.config.include_error_cases:
            error_cases = self._create_error_test_cases(criterion, test_type, ticket)
            scenario.test_cases.extend(error_cases)

        return scenario

    async def _generate_scenarios_from_description(
        self,
        ticket: Ticket,
    ) -> list[TestScenario]:
        """Generate scenarios from ticket description."""
        scenarios = []

        # Parse description for testable statements
        testable_items = self._extract_testable_items(ticket.description)

        for i, item in enumerate(testable_items):
            test_type = self._infer_test_type(item)

            scenario = TestScenario(
                id=uuid4(),
                name=f"Scenario {i + 1}: {item[:50]}...",
                description=item,
                source_ticket_id=ticket.id,
            )

            # Create basic test case
            test_case = TestCase(
                id=uuid4(),
                name=f"Test: {item[:40]}",
                description=f"Verify: {item}",
                test_type=test_type,
                priority=self._map_ticket_priority(ticket.priority),
                source_ticket_id=ticket.id,
                source_requirement=item,
                steps=[
                    TestStep(
                        order=1,
                        action="Set up test preconditions",
                        expected_result="System is in expected initial state",
                    ),
                    TestStep(
                        order=2,
                        action=f"Perform action: {item}",
                        expected_result="Action completes successfully",
                    ),
                    TestStep(
                        order=3,
                        action="Verify expected outcome",
                        expected_result="Outcome matches acceptance criteria",
                    ),
                ],
                tags=[test_type.value],
                component=ticket.component,
            )
            scenario.test_cases.append(test_case)

            scenarios.append(scenario)

        return scenarios

    async def _generate_security_tests(
        self,
        ticket: Ticket,
    ) -> list[TestScenario]:
        """Generate security-focused test scenarios."""
        scenarios = []

        # Common security test patterns
        security_patterns = [
            (
                "Authentication bypass",
                "Verify user cannot access protected resources without authentication",
            ),
            (
                "Authorization check",
                "Verify user cannot access resources outside their permissions",
            ),
            ("Input validation", "Verify system properly validates and sanitizes input"),
            ("SQL injection", "Verify system is protected against SQL injection attacks"),
            ("XSS prevention", "Verify system properly escapes output to prevent XSS"),
            ("CSRF protection", "Verify system has proper CSRF token validation"),
        ]

        scenario = TestScenario(
            id=uuid4(),
            name=f"Security Tests for {ticket.id}",
            description="Security-focused test scenarios",
            source_ticket_id=ticket.id,
            tags=["security"],
            priority=TestPriority.HIGH,
        )

        for name, description in security_patterns:
            test_case = TestCase(
                id=uuid4(),
                name=name,
                description=description,
                test_type=TestType.SECURITY,
                priority=TestPriority.HIGH,
                source_ticket_id=ticket.id,
                steps=[
                    TestStep(
                        order=1,
                        action=f"Attempt {name.lower()}",
                        expected_result="Attack should be blocked or neutralized",
                    ),
                    TestStep(
                        order=2,
                        action="Verify security logging",
                        expected_result="Security event should be logged",
                    ),
                ],
                tags=["security"],
            )
            scenario.test_cases.append(test_case)

        scenarios.append(scenario)
        return scenarios

    async def _generate_accessibility_tests(
        self,
        ticket: Ticket,
    ) -> list[TestScenario]:
        """Generate accessibility test scenarios."""
        scenarios = []

        # WCAG-based test patterns
        a11y_patterns = [
            (
                "Keyboard navigation",
                "All interactive elements are accessible via keyboard",
                "2.1.1",
            ),
            ("Focus visible", "Focus indicator is visible on all interactive elements", "2.4.7"),
            (
                "Color contrast",
                "Text has sufficient contrast ratio (4.5:1 for normal text)",
                "1.4.3",
            ),
            ("Alt text", "All images have appropriate alternative text", "1.1.1"),
            ("Form labels", "All form inputs have associated labels", "1.3.1"),
            ("Heading structure", "Page has logical heading structure", "1.3.1"),
            ("Screen reader", "Content is properly announced by screen readers", "4.1.2"),
        ]

        scenario = TestScenario(
            id=uuid4(),
            name=f"Accessibility Tests for {ticket.id}",
            description="WCAG 2.1 compliance test scenarios",
            source_ticket_id=ticket.id,
            tags=["accessibility", "wcag"],
            priority=TestPriority.HIGH,
        )

        for name, description, wcag_ref in a11y_patterns:
            test_case = TestCase(
                id=uuid4(),
                name=f"A11y: {name}",
                description=description,
                test_type=TestType.ACCESSIBILITY,
                priority=TestPriority.HIGH,
                source_ticket_id=ticket.id,
                steps=[
                    TestStep(
                        order=1,
                        action=f"Test {name.lower()}",
                        expected_result=f"Passes WCAG {wcag_ref} criterion",
                    ),
                ],
                tags=["accessibility", f"wcag-{wcag_ref}"],
            )
            scenario.test_cases.append(test_case)

        scenarios.append(scenario)
        return scenarios

    def _create_positive_test_case(
        self,
        criterion: str,
        test_type: TestType,
        ticket: Ticket,
    ) -> TestCase:
        """Create positive (happy path) test case."""
        return TestCase(
            id=uuid4(),
            name=f"Positive: {criterion[:40]}...",
            description=f"Verify that {criterion.lower()}",
            test_type=test_type,
            priority=TestPriority.CRITICAL,
            source_ticket_id=ticket.id,
            source_requirement=criterion,
            preconditions=["System is in valid state", "User is authenticated (if required)"],
            steps=[
                TestStep(
                    order=1,
                    action="Prepare valid test data",
                    expected_result="Test data is ready",
                ),
                TestStep(
                    order=2,
                    action=f"Execute: {self._extract_action(criterion)}",
                    expected_result="Action executes successfully",
                ),
                TestStep(
                    order=3,
                    action="Verify outcome",
                    expected_result=criterion,
                ),
            ],
            tags=["positive", "happy-path"],
            component=ticket.component,
        )

    def _create_negative_test_cases(
        self,
        criterion: str,
        test_type: TestType,
        ticket: Ticket,
    ) -> list[TestCase]:
        """Create negative test cases."""
        cases = []

        # Invalid input case
        cases.append(
            TestCase(
                id=uuid4(),
                name=f"Negative - Invalid input: {criterion[:30]}...",
                description=f"Verify system handles invalid input for: {criterion}",
                test_type=test_type,
                priority=TestPriority.HIGH,
                source_ticket_id=ticket.id,
                source_requirement=criterion,
                preconditions=["System is in valid state"],
                steps=[
                    TestStep(
                        order=1,
                        action="Prepare invalid test data",
                        expected_result="Invalid test data is ready",
                    ),
                    TestStep(
                        order=2,
                        action=f"Execute with invalid data: {self._extract_action(criterion)}",
                        expected_result="System rejects invalid input gracefully",
                    ),
                    TestStep(
                        order=3,
                        action="Verify error handling",
                        expected_result="Appropriate error message displayed",
                    ),
                ],
                tags=["negative", "invalid-input"],
                component=ticket.component,
            )
        )

        # Unauthorized access case
        cases.append(
            TestCase(
                id=uuid4(),
                name=f"Negative - Unauthorized: {criterion[:30]}...",
                description=f"Verify unauthorized access is prevented for: {criterion}",
                test_type=test_type,
                priority=TestPriority.HIGH,
                source_ticket_id=ticket.id,
                source_requirement=criterion,
                preconditions=["User is not authenticated or lacks permissions"],
                steps=[
                    TestStep(
                        order=1,
                        action="Attempt action without proper authorization",
                        expected_result="Access is denied",
                    ),
                    TestStep(
                        order=2,
                        action="Verify security response",
                        expected_result="Appropriate error code returned (401/403)",
                    ),
                ],
                tags=["negative", "security"],
                component=ticket.component,
            )
        )

        return cases

    def _create_boundary_test_cases(
        self,
        criterion: str,
        test_type: TestType,
        ticket: Ticket,
    ) -> list[TestCase]:
        """Create boundary value test cases."""
        cases = []

        # Detect if criterion involves numeric or length bounds
        has_bounds = any(
            word in criterion.lower()
            for word in ["maximum", "minimum", "limit", "at least", "at most", "between"]
        )

        if has_bounds:
            # Minimum boundary
            cases.append(
                TestCase(
                    id=uuid4(),
                    name=f"Boundary - Minimum: {criterion[:30]}...",
                    description=f"Verify behavior at minimum boundary for: {criterion}",
                    test_type=test_type,
                    priority=TestPriority.MEDIUM,
                    source_ticket_id=ticket.id,
                    source_requirement=criterion,
                    steps=[
                        TestStep(
                            order=1,
                            action="Test with minimum valid value",
                            expected_result="System accepts minimum value",
                        ),
                        TestStep(
                            order=2,
                            action="Test with value below minimum",
                            expected_result="System rejects value below minimum",
                        ),
                    ],
                    tags=["boundary", "minimum"],
                    component=ticket.component,
                )
            )

            # Maximum boundary
            cases.append(
                TestCase(
                    id=uuid4(),
                    name=f"Boundary - Maximum: {criterion[:30]}...",
                    description=f"Verify behavior at maximum boundary for: {criterion}",
                    test_type=test_type,
                    priority=TestPriority.MEDIUM,
                    source_ticket_id=ticket.id,
                    source_requirement=criterion,
                    steps=[
                        TestStep(
                            order=1,
                            action="Test with maximum valid value",
                            expected_result="System accepts maximum value",
                        ),
                        TestStep(
                            order=2,
                            action="Test with value above maximum",
                            expected_result="System rejects value above maximum",
                        ),
                    ],
                    tags=["boundary", "maximum"],
                    component=ticket.component,
                )
            )

        return cases

    def _create_edge_test_cases(
        self,
        criterion: str,
        test_type: TestType,
        ticket: Ticket,
    ) -> list[TestCase]:
        """Create edge case tests."""
        cases = []

        # Empty input case
        cases.append(
            TestCase(
                id=uuid4(),
                name=f"Edge - Empty input: {criterion[:30]}...",
                description=f"Verify behavior with empty/null input for: {criterion}",
                test_type=test_type,
                priority=TestPriority.MEDIUM,
                source_ticket_id=ticket.id,
                source_requirement=criterion,
                steps=[
                    TestStep(
                        order=1,
                        action="Provide empty/null input",
                        expected_result="System handles empty input gracefully",
                    ),
                ],
                tags=["edge-case", "empty-input"],
                component=ticket.component,
            )
        )

        # Special characters case
        cases.append(
            TestCase(
                id=uuid4(),
                name=f"Edge - Special chars: {criterion[:30]}...",
                description=f"Verify behavior with special characters for: {criterion}",
                test_type=test_type,
                priority=TestPriority.LOW,
                source_ticket_id=ticket.id,
                source_requirement=criterion,
                steps=[
                    TestStep(
                        order=1,
                        action="Provide input with special characters",
                        expected_result="System handles special characters properly",
                    ),
                ],
                tags=["edge-case", "special-chars"],
                component=ticket.component,
            )
        )

        return cases

    def _create_error_test_cases(
        self,
        criterion: str,
        test_type: TestType,
        ticket: Ticket,
    ) -> list[TestCase]:
        """Create error handling test cases."""
        cases = []

        # Network error case (for integration/E2E)
        if test_type in (TestType.INTEGRATION, TestType.E2E):
            cases.append(
                TestCase(
                    id=uuid4(),
                    name=f"Error - Network failure: {criterion[:30]}...",
                    description=f"Verify error handling during network failure for: {criterion}",
                    test_type=test_type,
                    priority=TestPriority.MEDIUM,
                    source_ticket_id=ticket.id,
                    source_requirement=criterion,
                    steps=[
                        TestStep(
                            order=1,
                            action="Simulate network failure",
                            expected_result="System handles network error gracefully",
                        ),
                        TestStep(
                            order=2,
                            action="Verify error message",
                            expected_result="User-friendly error message displayed",
                        ),
                        TestStep(
                            order=3,
                            action="Verify retry mechanism (if applicable)",
                            expected_result="System offers retry option",
                        ),
                    ],
                    tags=["error-handling", "network"],
                    component=ticket.component,
                )
            )

        # Timeout case
        cases.append(
            TestCase(
                id=uuid4(),
                name=f"Error - Timeout: {criterion[:30]}...",
                description=f"Verify behavior during timeout for: {criterion}",
                test_type=test_type,
                priority=TestPriority.LOW,
                source_ticket_id=ticket.id,
                source_requirement=criterion,
                steps=[
                    TestStep(
                        order=1,
                        action="Simulate timeout condition",
                        expected_result="System handles timeout gracefully",
                    ),
                ],
                tags=["error-handling", "timeout"],
                component=ticket.component,
            )
        )

        return cases

    def _infer_test_type(self, text: str) -> TestType:
        """Infer appropriate test type from text."""
        text_lower = text.lower()

        for keyword, test_type in self._keyword_to_test_type.items():
            if keyword in text_lower:
                return test_type

        # Default based on common patterns
        if any(word in text_lower for word in ["click", "button", "page", "form", "display"]):
            return TestType.E2E
        elif any(word in text_lower for word in ["api", "service", "database", "endpoint"]):
            return TestType.INTEGRATION

        return TestType.UNIT

    def _extract_action(self, criterion: str) -> str:
        """Extract the action part from a criterion."""
        for pattern in self._action_patterns:
            match = re.search(pattern, criterion.lower())
            if match:
                return match.group(1)

        # Fallback: use the whole criterion
        return criterion[:100]

    def _extract_testable_items(self, description: str) -> list[str]:
        """Extract testable items from description."""
        items = []

        # Split by common delimiters
        lines = description.split("\n")

        for line in lines:
            line = line.strip()

            # Skip empty lines
            if not line:
                continue

            # Look for bullet points or numbered items
            if line.startswith(("-", "*", "•")) or re.match(r"^\d+\.", line):
                # Clean up the line
                item = re.sub(r"^[-*•\d.]+\s*", "", line)
                if len(item) > 10:  # Minimum length for testable item
                    items.append(item)

            # Look for action words
            elif any(word in line.lower() for word in ["should", "must", "can", "will"]):
                items.append(line)

        return items[:10]  # Limit to 10 items

    def _map_ticket_priority(self, priority: str) -> TestPriority:
        """Map ticket priority to test priority."""
        priority_map = {
            "critical": TestPriority.CRITICAL,
            "highest": TestPriority.CRITICAL,
            "high": TestPriority.HIGH,
            "medium": TestPriority.MEDIUM,
            "low": TestPriority.LOW,
            "lowest": TestPriority.LOW,
        }
        return priority_map.get(priority.lower(), TestPriority.MEDIUM)

    def _calculate_statistics(
        self,
        result: GenerationResult,
        ticket: Ticket,
    ) -> GenerationResult:
        """Calculate coverage and other statistics."""
        if not result.test_suite:
            return result

        # Count by type and priority
        for scenario in result.test_suite.scenarios:
            for tc in scenario.test_cases:
                result.by_type[tc.test_type.value] = result.by_type.get(tc.test_type.value, 0) + 1
                result.by_priority[tc.priority.value] = (
                    result.by_priority.get(tc.priority.value, 0) + 1
                )

        # Calculate AC coverage
        covered_ac = set()
        for scenario in result.test_suite.scenarios:
            covered_ac.update(scenario.acceptance_criteria_covered)

        if ticket.acceptance_criteria:
            result.acceptance_criteria_coverage = (
                len(covered_ac) / len(ticket.acceptance_criteria) * 100
            )
        else:
            result.acceptance_criteria_coverage = 100.0

        # Calculate requirement coverage
        covered_req = set()
        for scenario in result.test_suite.scenarios:
            covered_req.update(scenario.requirements_covered)

        if ticket.requirements:
            result.requirement_coverage = len(covered_req) / len(ticket.requirements) * 100
        else:
            result.requirement_coverage = 100.0

        return result
