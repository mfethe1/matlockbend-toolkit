# SPDX-License-Identifier: MIT
"""
Test Analyzer

Analyzes test coverage, identifies gaps, and assesses risk.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from uuid import UUID, uuid4

from jiraflow.testing.generator import TestSuite, TestType


class RiskLevel(str, Enum):
    """Risk levels for test prioritization."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class GapType(str, Enum):
    """Types of test coverage gaps."""

    MISSING_POSITIVE = "missing_positive"
    MISSING_NEGATIVE = "missing_negative"
    MISSING_BOUNDARY = "missing_boundary"
    MISSING_EDGE_CASE = "missing_edge_case"
    MISSING_ERROR_HANDLING = "missing_error_handling"
    MISSING_INTEGRATION = "missing_integration"
    MISSING_E2E = "missing_e2e"
    MISSING_SECURITY = "missing_security"
    MISSING_ACCESSIBILITY = "missing_accessibility"
    MISSING_PERFORMANCE = "missing_performance"


@dataclass
class CoverageMetric:
    """A coverage metric."""

    name: str
    covered: int
    total: int
    percentage: float

    @classmethod
    def calculate(cls, name: str, covered: int, total: int) -> CoverageMetric:
        """Calculate coverage metric."""
        percentage = (covered / total * 100) if total > 0 else 0.0
        return cls(name=name, covered=covered, total=total, percentage=round(percentage, 1))


@dataclass
class TestGap:
    """An identified test coverage gap."""

    id: UUID
    gap_type: GapType
    severity: RiskLevel
    description: str

    # Context
    affected_requirement: str | None = None
    affected_acceptance_criteria: str | None = None
    affected_component: str | None = None

    # Recommendation
    recommended_test_count: int = 1
    recommended_test_types: list[TestType] = field(default_factory=list)
    example_test_description: str | None = None


@dataclass
class CoverageAnalysis:
    """Complete coverage analysis."""

    id: UUID
    analyzed_at: datetime

    # Overall metrics
    overall_coverage: float = 0.0

    # Detailed metrics
    requirement_coverage: CoverageMetric | None = None
    acceptance_criteria_coverage: CoverageMetric | None = None
    component_coverage: CoverageMetric | None = None

    # Coverage by type
    coverage_by_test_type: dict[str, CoverageMetric] = field(default_factory=dict)

    # Gaps
    gaps: list[TestGap] = field(default_factory=list)

    # Statistics
    total_test_cases: int = 0
    automated_test_cases: int = 0
    automation_percentage: float = 0.0


@dataclass
class RiskFactor:
    """A risk factor for test prioritization."""

    name: str
    weight: float
    score: float
    description: str


@dataclass
class RiskAssessment:
    """Risk assessment for testing."""

    id: UUID
    assessed_at: datetime

    # Overall risk
    overall_risk_level: RiskLevel = RiskLevel.MEDIUM
    overall_risk_score: float = 0.0

    # Risk factors
    risk_factors: list[RiskFactor] = field(default_factory=list)

    # High-risk areas
    high_risk_areas: list[str] = field(default_factory=list)

    # Recommendations
    testing_recommendations: list[str] = field(default_factory=list)
    priority_test_cases: list[str] = field(default_factory=list)


@dataclass
class RequirementMapping:
    """Mapping between requirements and tests."""

    requirement_id: str
    requirement_text: str
    test_case_ids: list[str] = field(default_factory=list)
    is_covered: bool = False
    coverage_percentage: float = 0.0


class TestAnalyzer:
    """
    Analyzes test coverage and identifies gaps.

    Features:
    - Coverage analysis
    - Gap identification
    - Risk assessment
    - Requirement traceability
    """

    def __init__(self) -> None:
        # Risk weights
        self._risk_weights = {
            "complexity": 0.2,
            "criticality": 0.3,
            "change_frequency": 0.15,
            "defect_history": 0.2,
            "coverage_gaps": 0.15,
        }

    def analyze_coverage(
        self,
        test_suite: TestSuite,
        requirements: list[str] | None = None,
        acceptance_criteria: list[str] | None = None,
        components: list[str] | None = None,
    ) -> CoverageAnalysis:
        """Analyze test coverage."""
        analysis = CoverageAnalysis(
            id=uuid4(),
            analyzed_at=datetime.now(UTC),
        )

        # Count tests
        all_test_cases = []
        for scenario in test_suite.scenarios:
            all_test_cases.extend(scenario.test_cases)

        analysis.total_test_cases = len(all_test_cases)
        analysis.automated_test_cases = sum(
            1 for tc in all_test_cases if tc.automation_status == "automated"
        )
        analysis.automation_percentage = (
            analysis.automated_test_cases / analysis.total_test_cases * 100
            if analysis.total_test_cases > 0
            else 0.0
        )

        # Requirement coverage
        if requirements:
            covered_reqs = set()
            for scenario in test_suite.scenarios:
                covered_reqs.update(scenario.requirements_covered)

            analysis.requirement_coverage = CoverageMetric.calculate(
                "Requirements",
                len(covered_reqs),
                len(requirements),
            )

        # Acceptance criteria coverage
        if acceptance_criteria:
            covered_ac = set()
            for scenario in test_suite.scenarios:
                covered_ac.update(scenario.acceptance_criteria_covered)

            analysis.acceptance_criteria_coverage = CoverageMetric.calculate(
                "Acceptance Criteria",
                len(covered_ac),
                len(acceptance_criteria),
            )

        # Component coverage
        if components:
            covered_components = set()
            for tc in all_test_cases:
                if tc.component:
                    covered_components.add(tc.component)

            analysis.component_coverage = CoverageMetric.calculate(
                "Components",
                len(covered_components),
                len(components),
            )

        # Coverage by test type
        test_type_counts: dict[str, int] = {}
        for tc in all_test_cases:
            type_key = tc.test_type.value
            test_type_counts[type_key] = test_type_counts.get(type_key, 0) + 1

        for test_type in TestType:
            count = test_type_counts.get(test_type.value, 0)
            analysis.coverage_by_test_type[test_type.value] = CoverageMetric.calculate(
                test_type.value,
                count,
                analysis.total_test_cases,
            )

        # Calculate overall coverage
        coverages = []
        if analysis.requirement_coverage:
            coverages.append(analysis.requirement_coverage.percentage)
        if analysis.acceptance_criteria_coverage:
            coverages.append(analysis.acceptance_criteria_coverage.percentage)

        analysis.overall_coverage = sum(coverages) / len(coverages) if coverages else 0.0

        # Identify gaps
        analysis.gaps = self._identify_gaps(
            test_suite,
            requirements,
            acceptance_criteria,
            components,
        )

        return analysis

    def assess_risk(
        self,
        test_suite: TestSuite,
        coverage_analysis: CoverageAnalysis,
        complexity_score: float = 0.5,
        criticality_score: float = 0.5,
        change_frequency: float = 0.5,
        defect_history: float = 0.5,
    ) -> RiskAssessment:
        """Assess testing risk."""
        assessment = RiskAssessment(
            id=uuid4(),
            assessed_at=datetime.now(UTC),
        )

        # Calculate risk factors
        factors = []

        # Complexity factor
        factors.append(
            RiskFactor(
                name="Code Complexity",
                weight=self._risk_weights["complexity"],
                score=complexity_score,
                description="Complexity of the code being tested",
            )
        )

        # Criticality factor
        factors.append(
            RiskFactor(
                name="Business Criticality",
                weight=self._risk_weights["criticality"],
                score=criticality_score,
                description="Business impact of failures",
            )
        )

        # Change frequency factor
        factors.append(
            RiskFactor(
                name="Change Frequency",
                weight=self._risk_weights["change_frequency"],
                score=change_frequency,
                description="How often the code changes",
            )
        )

        # Defect history factor
        factors.append(
            RiskFactor(
                name="Defect History",
                weight=self._risk_weights["defect_history"],
                score=defect_history,
                description="Historical defect rate",
            )
        )

        # Coverage gaps factor
        gap_score = min(len(coverage_analysis.gaps) / 10, 1.0)
        factors.append(
            RiskFactor(
                name="Coverage Gaps",
                weight=self._risk_weights["coverage_gaps"],
                score=gap_score,
                description=f"{len(coverage_analysis.gaps)} coverage gaps identified",
            )
        )

        assessment.risk_factors = factors

        # Calculate overall risk score
        assessment.overall_risk_score = sum(f.weight * f.score for f in factors)

        # Determine risk level
        if assessment.overall_risk_score >= 0.75:
            assessment.overall_risk_level = RiskLevel.CRITICAL
        elif assessment.overall_risk_score >= 0.5:
            assessment.overall_risk_level = RiskLevel.HIGH
        elif assessment.overall_risk_score >= 0.25:
            assessment.overall_risk_level = RiskLevel.MEDIUM
        else:
            assessment.overall_risk_level = RiskLevel.LOW

        # Identify high-risk areas
        assessment.high_risk_areas = self._identify_high_risk_areas(
            coverage_analysis,
            factors,
        )

        # Generate recommendations
        assessment.testing_recommendations = self._generate_recommendations(
            coverage_analysis,
            assessment,
        )

        # Identify priority test cases
        assessment.priority_test_cases = self._identify_priority_tests(
            test_suite,
            assessment,
        )

        return assessment

    def create_traceability_matrix(
        self,
        test_suite: TestSuite,
        requirements: list[str],
    ) -> list[RequirementMapping]:
        """Create requirement-to-test traceability matrix."""
        mappings = []

        for req in requirements:
            mapping = RequirementMapping(
                requirement_id=f"REQ-{requirements.index(req) + 1}",
                requirement_text=req,
            )

            # Find tests covering this requirement
            for scenario in test_suite.scenarios:
                if req in scenario.requirements_covered:
                    for tc in scenario.test_cases:
                        mapping.test_case_ids.append(str(tc.id))

                # Also check by source requirement
                for tc in scenario.test_cases:
                    if tc.source_requirement and req in tc.source_requirement:
                        if str(tc.id) not in mapping.test_case_ids:
                            mapping.test_case_ids.append(str(tc.id))

            mapping.is_covered = len(mapping.test_case_ids) > 0
            # Rough coverage estimate
            mapping.coverage_percentage = min(len(mapping.test_case_ids) * 25, 100)

            mappings.append(mapping)

        return mappings

    def _identify_gaps(
        self,
        test_suite: TestSuite,
        requirements: list[str] | None,
        acceptance_criteria: list[str] | None,
        components: list[str] | None,
    ) -> list[TestGap]:
        """Identify coverage gaps."""
        gaps = []

        # Collect all test cases
        all_test_cases = []
        for scenario in test_suite.scenarios:
            all_test_cases.extend(scenario.test_cases)

        # Check for missing test types
        test_types_present = {tc.test_type for tc in all_test_cases}

        if TestType.UNIT not in test_types_present:
            gaps.append(
                TestGap(
                    id=uuid4(),
                    gap_type=GapType.MISSING_POSITIVE,
                    severity=RiskLevel.HIGH,
                    description="No unit tests found",
                    recommended_test_count=5,
                    recommended_test_types=[TestType.UNIT],
                    example_test_description="Add unit tests for core business logic",
                )
            )

        if TestType.INTEGRATION not in test_types_present:
            gaps.append(
                TestGap(
                    id=uuid4(),
                    gap_type=GapType.MISSING_INTEGRATION,
                    severity=RiskLevel.HIGH,
                    description="No integration tests found",
                    recommended_test_count=3,
                    recommended_test_types=[TestType.INTEGRATION],
                    example_test_description="Add integration tests for API endpoints",
                )
            )

        if TestType.E2E not in test_types_present:
            gaps.append(
                TestGap(
                    id=uuid4(),
                    gap_type=GapType.MISSING_E2E,
                    severity=RiskLevel.MEDIUM,
                    description="No E2E tests found",
                    recommended_test_count=2,
                    recommended_test_types=[TestType.E2E],
                    example_test_description="Add E2E tests for critical user flows",
                )
            )

        if TestType.SECURITY not in test_types_present:
            gaps.append(
                TestGap(
                    id=uuid4(),
                    gap_type=GapType.MISSING_SECURITY,
                    severity=RiskLevel.HIGH,
                    description="No security tests found",
                    recommended_test_count=3,
                    recommended_test_types=[TestType.SECURITY],
                    example_test_description="Add security tests for authentication and authorization",
                )
            )

        if TestType.ACCESSIBILITY not in test_types_present:
            gaps.append(
                TestGap(
                    id=uuid4(),
                    gap_type=GapType.MISSING_ACCESSIBILITY,
                    severity=RiskLevel.MEDIUM,
                    description="No accessibility tests found",
                    recommended_test_count=2,
                    recommended_test_types=[TestType.ACCESSIBILITY],
                    example_test_description="Add accessibility tests for WCAG compliance",
                )
            )

        # Check for missing negative tests
        has_negative = any("negative" in (tc.tags or []) for tc in all_test_cases)
        if not has_negative:
            gaps.append(
                TestGap(
                    id=uuid4(),
                    gap_type=GapType.MISSING_NEGATIVE,
                    severity=RiskLevel.HIGH,
                    description="No negative/error case tests found",
                    recommended_test_count=3,
                    example_test_description="Add tests for invalid inputs and error conditions",
                )
            )

        # Check for missing boundary tests
        has_boundary = any("boundary" in (tc.tags or []) for tc in all_test_cases)
        if not has_boundary:
            gaps.append(
                TestGap(
                    id=uuid4(),
                    gap_type=GapType.MISSING_BOUNDARY,
                    severity=RiskLevel.MEDIUM,
                    description="No boundary value tests found",
                    recommended_test_count=2,
                    example_test_description="Add tests for min/max boundary values",
                )
            )

        # Check uncovered requirements
        if requirements:
            covered_reqs = set()
            for scenario in test_suite.scenarios:
                covered_reqs.update(scenario.requirements_covered)

            for req in requirements:
                if req not in covered_reqs:
                    gaps.append(
                        TestGap(
                            id=uuid4(),
                            gap_type=GapType.MISSING_POSITIVE,
                            severity=RiskLevel.HIGH,
                            description=f"Requirement not covered: {req[:50]}...",
                            affected_requirement=req,
                            recommended_test_count=2,
                        )
                    )

        # Check uncovered acceptance criteria
        if acceptance_criteria:
            covered_ac = set()
            for scenario in test_suite.scenarios:
                covered_ac.update(scenario.acceptance_criteria_covered)

            for ac in acceptance_criteria:
                if ac not in covered_ac:
                    gaps.append(
                        TestGap(
                            id=uuid4(),
                            gap_type=GapType.MISSING_POSITIVE,
                            severity=RiskLevel.CRITICAL,
                            description=f"AC not covered: {ac[:50]}...",
                            affected_acceptance_criteria=ac,
                            recommended_test_count=2,
                        )
                    )

        return gaps

    def _identify_high_risk_areas(
        self,
        coverage_analysis: CoverageAnalysis,
        risk_factors: list[RiskFactor],
    ) -> list[str]:
        """Identify high-risk areas needing attention."""
        areas = []

        # Low coverage areas
        if coverage_analysis.overall_coverage < 60:
            areas.append("Low overall test coverage")

        if (
            coverage_analysis.acceptance_criteria_coverage
            and coverage_analysis.acceptance_criteria_coverage.percentage < 80
        ):
            areas.append("Incomplete acceptance criteria coverage")

        if (
            coverage_analysis.requirement_coverage
            and coverage_analysis.requirement_coverage.percentage < 80
        ):
            areas.append("Incomplete requirement coverage")

        # High-risk factors
        for factor in risk_factors:
            if factor.score >= 0.7:
                areas.append(f"High {factor.name.lower()}")

        # Missing test types
        for gap in coverage_analysis.gaps:
            if gap.severity in (RiskLevel.CRITICAL, RiskLevel.HIGH):
                areas.append(gap.description)

        return areas[:10]  # Limit to top 10

    def _generate_recommendations(
        self,
        coverage_analysis: CoverageAnalysis,
        risk_assessment: RiskAssessment,
    ) -> list[str]:
        """Generate testing recommendations."""
        recommendations = []

        # Coverage-based recommendations
        if coverage_analysis.overall_coverage < 80:
            recommendations.append(
                f"Increase overall test coverage from {coverage_analysis.overall_coverage:.1f}% to at least 80%"
            )

        if coverage_analysis.automation_percentage < 70:
            recommendations.append(
                f"Increase test automation from {coverage_analysis.automation_percentage:.1f}% to at least 70%"
            )

        # Gap-based recommendations
        critical_gaps = [g for g in coverage_analysis.gaps if g.severity == RiskLevel.CRITICAL]
        if critical_gaps:
            recommendations.append(
                f"Address {len(critical_gaps)} critical coverage gaps immediately"
            )

        high_gaps = [g for g in coverage_analysis.gaps if g.severity == RiskLevel.HIGH]
        if high_gaps:
            recommendations.append(f"Plan to address {len(high_gaps)} high-priority coverage gaps")

        # Risk-based recommendations
        if risk_assessment.overall_risk_level in (RiskLevel.CRITICAL, RiskLevel.HIGH):
            recommendations.append("Prioritize testing for high-risk functionality")
            recommendations.append("Consider additional code reviews for risky areas")

        # Test type recommendations
        for type_name, metric in coverage_analysis.coverage_by_test_type.items():
            if metric.covered == 0 and type_name in ("unit", "integration"):
                recommendations.append(f"Add {type_name} tests to improve reliability")

        return recommendations[:10]  # Limit to top 10

    def _identify_priority_tests(
        self,
        test_suite: TestSuite,
        risk_assessment: RiskAssessment,
    ) -> list[str]:
        """Identify priority test cases to run."""
        priority_tests = []

        # Collect all test cases with priority
        for scenario in test_suite.scenarios:
            for tc in scenario.test_cases:
                if tc.priority.value in ("critical", "high"):
                    priority_tests.append(f"{tc.name} ({tc.test_type.value})")

        # Limit and deduplicate
        return list(dict.fromkeys(priority_tests))[:20]
