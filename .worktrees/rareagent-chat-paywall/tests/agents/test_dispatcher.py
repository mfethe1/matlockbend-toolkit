"""Tests for agent dispatcher with corrected TriageResult interface."""

from unittest.mock import patch
from uuid import uuid4

import pytest

from jiraflow.agents.dispatcher import AgentDispatcher
from jiraflow.agents.task import TaskPriority, TaskType
from jiraflow.triage.models import (
    CodeLocation,
    ComplexityLevel,
    RiskLevel,
    TicketAnalysis,
    TicketCategory,
    TicketPriority,
    TriageRecommendation,
    TriageResult,
)


class TestAgentDispatcher:
    """Tests for AgentDispatcher with correct TriageResult interface."""

    @pytest.fixture
    def dispatcher(self):
        """Create dispatcher fixture."""
        return AgentDispatcher()

    @pytest.fixture
    def sample_analysis(self):
        """Create sample ticket analysis."""
        return TicketAnalysis(
            category=TicketCategory.BUG_FIX,
            priority=TicketPriority.HIGH,
            complexity=ComplexityLevel.SIMPLE,
            problem_summary="NullPointerException in UserService.getUserById",
            root_cause_hypothesis="Missing null check on user lookup",
            affected_areas=["user-service", "authentication"],
            code_locations=[
                CodeLocation(
                    file_path="src/services/UserService.java",
                    function_name="getUserById",
                    line_number=45,
                    confidence=0.9,
                    source="stack_trace",
                ),
            ],
            technologies_involved=["Java", "Spring"],
            acceptance_criteria=[
                "Return Optional.empty() for invalid IDs",
                "Add null check before accessing user object",
            ],
            test_requirements=["Unit test for null ID case"],
            has_clear_requirements=True,
            reproduction_steps=["Call getUserById(-1)", "Observe NPE"],
            expected_behavior="Return Optional.empty()",
            actual_behavior="NPE thrown",
            suggested_approach="Add null check and return Optional.empty()",
            extraction_confidence=0.92,
        )

    @pytest.fixture
    def automation_ready_triage(self, sample_analysis):
        """Create automation-ready triage result."""
        return TriageResult(
            ticket_id="TEST-123",
            organization_id=uuid4(),
            overall_score=85,
            recommendation=TriageRecommendation.AUTO,
            confidence=0.9,
            risk_level=RiskLevel.LOW,
            analysis=sample_analysis,
            automation_ready=True,
            automation_blockers=[],
            next_steps=["Create branch", "Implement fix", "Submit PR"],
        )

    @pytest.fixture
    def not_automation_ready_triage(self, sample_analysis):
        """Create triage result that is NOT automation-ready."""
        return TriageResult(
            ticket_id="TEST-456",
            organization_id=uuid4(),
            overall_score=45,
            recommendation=TriageRecommendation.MANUAL,
            confidence=0.6,
            risk_level=RiskLevel.HIGH,
            analysis=sample_analysis,
            automation_ready=False,
            automation_blockers=["Unclear requirements", "High risk changes"],
            next_steps=["Clarify requirements with stakeholder"],
        )

    @pytest.mark.asyncio
    async def test_dispatch_returns_none_when_not_automation_ready(
        self, dispatcher, not_automation_ready_triage
    ):
        """Dispatcher should return None when ticket is not automation-ready."""
        result = await dispatcher.dispatch_from_triage(
            ticket_id="TEST-456",
            triage_result=not_automation_ready_triage,
            organization_id=uuid4(),
            repository_url="https://github.com/org/repo",
            auto_execute=False,
        )

        assert result is None

    @pytest.mark.asyncio
    async def test_dispatch_creates_task_when_automation_ready(
        self, dispatcher, automation_ready_triage
    ):
        """Dispatcher should create task when automation-ready."""
        with patch.object(dispatcher, "_generate_instructions", return_value="Test instructions"):
            result = await dispatcher.dispatch_from_triage(
                ticket_id="TEST-123",
                triage_result=automation_ready_triage,
                organization_id=automation_ready_triage.organization_id,
                repository_url="https://github.com/org/repo",
                auto_execute=False,
            )

            assert result is not None
            assert result.ticket_id == "TEST-123"
            assert result.task_type == TaskType.FIX_BUG

    @pytest.mark.asyncio
    async def test_dispatch_extracts_target_files_from_code_locations(
        self, dispatcher, automation_ready_triage
    ):
        """Dispatcher should extract target files from analysis.code_locations."""
        with patch.object(dispatcher, "_generate_instructions", return_value="Test instructions"):
            result = await dispatcher.dispatch_from_triage(
                ticket_id="TEST-123",
                triage_result=automation_ready_triage,
                organization_id=automation_ready_triage.organization_id,
                repository_url="https://github.com/org/repo",
                auto_execute=False,
            )

            assert result is not None
            assert "src/services/UserService.java" in result.target_files

    @pytest.mark.asyncio
    async def test_dispatch_uses_problem_summary_as_description(
        self, dispatcher, automation_ready_triage
    ):
        """Dispatcher should use analysis.problem_summary for task description."""
        with patch.object(dispatcher, "_generate_instructions", return_value="Test instructions"):
            result = await dispatcher.dispatch_from_triage(
                ticket_id="TEST-123",
                triage_result=automation_ready_triage,
                organization_id=automation_ready_triage.organization_id,
                repository_url="https://github.com/org/repo",
                auto_execute=False,
            )

            assert result is not None
            assert "NullPointerException" in result.description


class TestDispatcherTaskTypeMapping:
    """Tests for task type determination from triage."""

    @pytest.fixture
    def dispatcher(self):
        """Create dispatcher fixture."""
        return AgentDispatcher()

    def _create_triage_with_category(self, category: TicketCategory) -> TriageResult:
        """Helper to create triage result with specific category."""
        analysis = TicketAnalysis(
            category=category,
            priority=TicketPriority.MEDIUM,
            complexity=ComplexityLevel.SIMPLE,
            problem_summary="Test problem",
            has_clear_requirements=True,
            extraction_confidence=0.8,
        )
        return TriageResult(
            ticket_id="TEST-999",
            organization_id=uuid4(),
            overall_score=80,
            recommendation=TriageRecommendation.AUTO,
            confidence=0.85,
            risk_level=RiskLevel.LOW,
            analysis=analysis,
            automation_ready=True,
            automation_blockers=[],
        )

    def test_bug_fix_category_maps_to_fix_bug_type(self, dispatcher):
        """BUG_FIX category should map to FIX_BUG task type."""
        triage = self._create_triage_with_category(TicketCategory.BUG_FIX)
        task_type = dispatcher._determine_task_type(triage)
        assert task_type == TaskType.FIX_BUG

    def test_feature_category_maps_to_implement_feature_type(self, dispatcher):
        """FEATURE category should map to IMPLEMENT_FEATURE task type."""
        triage = self._create_triage_with_category(TicketCategory.FEATURE)
        task_type = dispatcher._determine_task_type(triage)
        assert task_type == TaskType.IMPLEMENT_FEATURE

    def test_refactor_category_maps_to_refactor_type(self, dispatcher):
        """REFACTOR category should map to REFACTOR task type."""
        triage = self._create_triage_with_category(TicketCategory.REFACTOR)
        task_type = dispatcher._determine_task_type(triage)
        assert task_type == TaskType.REFACTOR

    def test_test_category_maps_to_write_tests_type(self, dispatcher):
        """TEST category should map to WRITE_TESTS task type."""
        triage = self._create_triage_with_category(TicketCategory.TEST)
        task_type = dispatcher._determine_task_type(triage)
        assert task_type == TaskType.WRITE_TESTS

    def test_documentation_category_maps_to_documentation_type(self, dispatcher):
        """DOCUMENTATION category should map to DOCUMENTATION task type."""
        triage = self._create_triage_with_category(TicketCategory.DOCUMENTATION)
        task_type = dispatcher._determine_task_type(triage)
        assert task_type == TaskType.DOCUMENTATION

    def test_security_category_maps_to_security_scan_type(self, dispatcher):
        """SECURITY category should map to SECURITY_SCAN task type."""
        triage = self._create_triage_with_category(TicketCategory.SECURITY)
        task_type = dispatcher._determine_task_type(triage)
        assert task_type == TaskType.SECURITY_SCAN


class TestDispatcherPriorityCalculation:
    """Tests for priority calculation from triage."""

    @pytest.fixture
    def dispatcher(self):
        """Create dispatcher fixture."""
        return AgentDispatcher()

    def _create_triage_with_priority_and_risk(
        self, priority: TicketPriority, risk: RiskLevel, score: int
    ) -> TriageResult:
        """Helper to create triage with specific priority and risk."""
        analysis = TicketAnalysis(
            category=TicketCategory.BUG_FIX,
            priority=priority,
            complexity=ComplexityLevel.SIMPLE,
            problem_summary="Test",
            has_clear_requirements=True,
            extraction_confidence=0.8,
        )
        return TriageResult(
            ticket_id="TEST-999",
            organization_id=uuid4(),
            overall_score=score,
            recommendation=TriageRecommendation.AUTO,
            confidence=0.85,
            risk_level=risk,
            analysis=analysis,
            automation_ready=True,
            automation_blockers=[],
        )

    def test_critical_priority_with_high_risk_is_critical(self, dispatcher):
        """Critical priority + high risk should result in CRITICAL task priority."""
        triage = self._create_triage_with_priority_and_risk(
            TicketPriority.CRITICAL, RiskLevel.HIGH, 90
        )
        task_priority = dispatcher._calculate_priority(triage)
        assert task_priority == TaskPriority.CRITICAL

    def test_low_priority_with_low_risk_is_low(self, dispatcher):
        """Low priority + low risk + low score should result in LOW task priority."""
        triage = self._create_triage_with_priority_and_risk(TicketPriority.LOW, RiskLevel.LOW, 30)
        task_priority = dispatcher._calculate_priority(triage)
        assert task_priority == TaskPriority.LOW


class TestDispatcherConstraints:
    """Tests for constraint calculation."""

    @pytest.fixture
    def dispatcher(self):
        """Create dispatcher fixture."""
        return AgentDispatcher()

    def _create_triage_with_complexity(self, complexity: ComplexityLevel) -> TriageResult:
        """Helper to create triage with specific complexity."""
        analysis = TicketAnalysis(
            category=TicketCategory.BUG_FIX,
            priority=TicketPriority.MEDIUM,
            complexity=complexity,
            problem_summary="Test",
            has_clear_requirements=True,
            extraction_confidence=0.8,
        )
        return TriageResult(
            ticket_id="TEST-999",
            organization_id=uuid4(),
            overall_score=80,
            recommendation=TriageRecommendation.AUTO,
            confidence=0.85,
            risk_level=RiskLevel.LOW,
            analysis=analysis,
            automation_ready=True,
            automation_blockers=[],
        )

    def test_trivial_complexity_has_lowest_limits(self, dispatcher):
        """Trivial complexity should have lowest file/line limits."""
        triage = self._create_triage_with_complexity(ComplexityLevel.TRIVIAL)
        constraints = dispatcher._calculate_constraints(triage)

        assert constraints["max_files"] == 3
        assert constraints["max_lines"] == 100
        assert constraints["require_review"] is False

    def test_simple_complexity_does_not_require_review(self, dispatcher):
        """Simple complexity should not require review."""
        triage = self._create_triage_with_complexity(ComplexityLevel.SIMPLE)
        constraints = dispatcher._calculate_constraints(triage)

        assert constraints["require_review"] is False

    def test_moderate_complexity_requires_review(self, dispatcher):
        """Moderate complexity should require review."""
        triage = self._create_triage_with_complexity(ComplexityLevel.MODERATE)
        constraints = dispatcher._calculate_constraints(triage)

        assert constraints["require_review"] is True

    def test_very_complex_has_highest_limits(self, dispatcher):
        """Very complex should have highest file/line limits."""
        triage = self._create_triage_with_complexity(ComplexityLevel.VERY_COMPLEX)
        constraints = dispatcher._calculate_constraints(triage)

        assert constraints["max_files"] == 30
        assert constraints["max_lines"] == 2000
        assert constraints["require_review"] is True


class TestDispatcherInstructionGeneration:
    """Tests for instruction generation."""

    @pytest.fixture
    def dispatcher(self):
        """Create dispatcher fixture."""
        return AgentDispatcher()

    @pytest.fixture
    def sample_triage(self):
        """Create sample triage for instruction tests."""
        analysis = TicketAnalysis(
            category=TicketCategory.BUG_FIX,
            priority=TicketPriority.HIGH,
            complexity=ComplexityLevel.SIMPLE,
            problem_summary="NPE in getUserById",
            suggested_approach="Add null check",
            code_locations=[
                CodeLocation(
                    file_path="src/UserService.java",
                    function_name="getUserById",
                    confidence=0.9,
                )
            ],
            acceptance_criteria=["Return Optional.empty() for null"],
            test_requirements=["Add unit test for null case"],
            reproduction_steps=["Call with null ID", "Observe NPE"],
            has_clear_requirements=True,
            extraction_confidence=0.9,
        )
        return TriageResult(
            ticket_id="TEST-123",
            organization_id=uuid4(),
            overall_score=85,
            recommendation=TriageRecommendation.AUTO,
            confidence=0.9,
            risk_level=RiskLevel.LOW,
            analysis=analysis,
            automation_ready=True,
            automation_blockers=[],
        )

    def test_instructions_include_problem_summary(self, dispatcher, sample_triage):
        """Instructions should include problem summary."""
        instructions = dispatcher._generate_instructions(sample_triage, TaskType.FIX_BUG)
        assert "NPE in getUserById" in instructions

    def test_instructions_include_suggested_approach(self, dispatcher, sample_triage):
        """Instructions should include suggested approach."""
        instructions = dispatcher._generate_instructions(sample_triage, TaskType.FIX_BUG)
        assert "Add null check" in instructions

    def test_instructions_include_target_files(self, dispatcher, sample_triage):
        """Instructions should include target files."""
        instructions = dispatcher._generate_instructions(sample_triage, TaskType.FIX_BUG)
        assert "src/UserService.java" in instructions

    def test_instructions_include_acceptance_criteria(self, dispatcher, sample_triage):
        """Instructions should include acceptance criteria."""
        instructions = dispatcher._generate_instructions(sample_triage, TaskType.FIX_BUG)
        assert "Acceptance Criteria" in instructions
        assert "Optional.empty()" in instructions

    def test_bug_fix_instructions_include_reproduction_steps(self, dispatcher, sample_triage):
        """Bug fix instructions should include reproduction steps."""
        instructions = dispatcher._generate_instructions(sample_triage, TaskType.FIX_BUG)
        assert "Reproduction Steps" in instructions


class TestDispatcherEdgeCases:
    """Edge case tests for dispatcher error handling and boundaries."""

    @pytest.fixture
    def dispatcher(self):
        """Create dispatcher fixture."""
        from jiraflow.agents.dispatcher import AgentDispatcher

        return AgentDispatcher()

    def test_dispatch_with_missing_analysis_fields(self, dispatcher):
        """Dispatcher should handle triage results with missing optional fields."""
        # Minimal analysis with no optional fields
        analysis = TicketAnalysis(
            category=TicketCategory.BUG_FIX,
            priority=TicketPriority.MEDIUM,
            complexity=ComplexityLevel.SIMPLE,
            problem_summary="Bug",
            has_clear_requirements=True,
            extraction_confidence=0.7,
            # No optional fields like code_locations, suggested_approach, etc.
        )

        triage = TriageResult(
            ticket_id="TEST-001",
            organization_id=uuid4(),
            overall_score=70,
            recommendation=TriageRecommendation.AUTO,
            confidence=0.7,
            risk_level=RiskLevel.LOW,
            analysis=analysis,
            automation_ready=True,
            automation_blockers=[],
            # No optional fields
        )

        # Should not crash
        task_type = dispatcher._determine_task_type(triage)
        assert task_type == TaskType.FIX_BUG

    def test_dispatch_with_zero_score(self, dispatcher):
        """Dispatcher should handle zero-score triage results."""
        analysis = TicketAnalysis(
            category=TicketCategory.BUG_FIX,
            priority=TicketPriority.LOW,
            complexity=ComplexityLevel.COMPLEX,
            problem_summary="Unclear bug",
            has_clear_requirements=False,
            extraction_confidence=0.0,
        )

        triage = TriageResult(
            ticket_id="TEST-001",
            organization_id=uuid4(),
            overall_score=0,  # Zero score
            recommendation=TriageRecommendation.MANUAL,
            confidence=0.0,
            risk_level=RiskLevel.HIGH,
            analysis=analysis,
            automation_ready=False,
            automation_blockers=["Everything unclear"],
        )

        priority = dispatcher._calculate_priority(triage)
        # Should still return a valid priority
        assert priority in [
            TaskPriority.LOW,
            TaskPriority.MEDIUM,
            TaskPriority.HIGH,
            TaskPriority.CRITICAL,
        ]

    def test_dispatch_with_max_score(self, dispatcher):
        """Dispatcher should handle perfect-score triage results."""
        analysis = TicketAnalysis(
            category=TicketCategory.BUG_FIX,
            priority=TicketPriority.CRITICAL,
            complexity=ComplexityLevel.SIMPLE,
            problem_summary="Clear bug",
            has_clear_requirements=True,
            extraction_confidence=1.0,
        )

        triage = TriageResult(
            ticket_id="TEST-001",
            organization_id=uuid4(),
            overall_score=100,  # Perfect score
            recommendation=TriageRecommendation.AUTO,
            confidence=1.0,
            risk_level=RiskLevel.CRITICAL,  # High risk for critical priority
            analysis=analysis,
            automation_ready=True,
            automation_blockers=[],
        )

        priority = dispatcher._calculate_priority(triage)
        # With CRITICAL priority (40) + CRITICAL risk (40) + max score (20) = 100 >= 80
        assert priority == TaskPriority.CRITICAL

    def test_instructions_with_empty_problem_summary(self, dispatcher):
        """Instructions should handle empty problem summary."""
        analysis = TicketAnalysis(
            category=TicketCategory.BUG_FIX,
            priority=TicketPriority.MEDIUM,
            complexity=ComplexityLevel.SIMPLE,
            problem_summary="",  # Empty summary
            has_clear_requirements=True,
            extraction_confidence=0.5,
        )

        triage = TriageResult(
            ticket_id="TEST-001",
            organization_id=uuid4(),
            overall_score=60,
            recommendation=TriageRecommendation.ASSIST,
            confidence=0.5,
            risk_level=RiskLevel.MEDIUM,
            analysis=analysis,
            automation_ready=False,
            automation_blockers=[],
        )

        instructions = dispatcher._generate_instructions(triage, TaskType.FIX_BUG)
        # Should not crash and should still produce some output
        assert isinstance(instructions, str)

    def test_constraints_with_extreme_complexity(self, dispatcher):
        """Constraints should handle extreme complexity levels."""
        analysis = TicketAnalysis(
            category=TicketCategory.FEATURE,
            priority=TicketPriority.HIGH,
            complexity=ComplexityLevel.VERY_COMPLEX,
            problem_summary="Massive refactor",
            has_clear_requirements=True,
            extraction_confidence=0.8,
        )

        triage = TriageResult(
            ticket_id="TEST-001",
            organization_id=uuid4(),
            overall_score=50,
            recommendation=TriageRecommendation.MANUAL,
            confidence=0.5,
            risk_level=RiskLevel.HIGH,
            analysis=analysis,
            automation_ready=False,
            automation_blockers=["Too complex"],
        )

        constraints = dispatcher._calculate_constraints(triage)
        # Should have strict constraints
        assert constraints["max_files"] > 0
        assert constraints["max_lines"] > 0
        assert constraints["require_tests"] is True
        assert constraints["require_review"] is True

    def test_task_type_for_unknown_category(self, dispatcher):
        """Task type determination should handle edge categories."""
        analysis = TicketAnalysis(
            category=TicketCategory.INFRASTRUCTURE,
            priority=TicketPriority.MEDIUM,
            complexity=ComplexityLevel.MODERATE,
            problem_summary="Infra work",
            has_clear_requirements=True,
            extraction_confidence=0.7,
        )

        triage = TriageResult(
            ticket_id="TEST-001",
            organization_id=uuid4(),
            overall_score=70,
            recommendation=TriageRecommendation.AUTO,
            confidence=0.7,
            risk_level=RiskLevel.MEDIUM,
            analysis=analysis,
            automation_ready=True,
            automation_blockers=[],
        )

        task_type = dispatcher._determine_task_type(triage)
        # Should fall back to a sensible default
        assert task_type is not None

    def test_priority_calculation_all_risk_levels(self, dispatcher):
        """Priority calculation should handle all risk levels."""
        for risk_level in RiskLevel:
            analysis = TicketAnalysis(
                category=TicketCategory.BUG_FIX,
                priority=TicketPriority.MEDIUM,
                complexity=ComplexityLevel.SIMPLE,
                problem_summary="Test",
                has_clear_requirements=True,
                extraction_confidence=0.7,
            )

            triage = TriageResult(
                ticket_id="TEST-001",
                organization_id=uuid4(),
                overall_score=70,
                recommendation=TriageRecommendation.AUTO,
                confidence=0.7,
                risk_level=risk_level,
                analysis=analysis,
                automation_ready=True,
                automation_blockers=[],
            )

            priority = dispatcher._calculate_priority(triage)
            assert priority in [
                TaskPriority.LOW,
                TaskPriority.MEDIUM,
                TaskPriority.HIGH,
                TaskPriority.CRITICAL,
            ]

    def test_constraints_all_complexity_levels(self, dispatcher):
        """Constraints calculation should handle all complexity levels."""
        for complexity in ComplexityLevel:
            analysis = TicketAnalysis(
                category=TicketCategory.BUG_FIX,
                priority=TicketPriority.MEDIUM,
                complexity=complexity,
                problem_summary="Test",
                has_clear_requirements=True,
                extraction_confidence=0.7,
            )

            triage = TriageResult(
                ticket_id="TEST-001",
                organization_id=uuid4(),
                overall_score=70,
                recommendation=TriageRecommendation.AUTO,
                confidence=0.7,
                risk_level=RiskLevel.LOW,
                analysis=analysis,
                automation_ready=True,
                automation_blockers=[],
            )

            constraints = dispatcher._calculate_constraints(triage)
            assert "max_files" in constraints
            assert "max_lines" in constraints
            assert constraints["max_files"] > 0
            assert constraints["max_lines"] > 0
