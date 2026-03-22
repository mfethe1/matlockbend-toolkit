"""Tests for triage engine."""

from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest

from jiraflow.triage.engine import TicketInput, TriageEngine
from jiraflow.triage.models import (
    ComplexityLevel,
    RiskLevel,
    TicketAnalysis,
    TicketCategory,
    TicketPriority,
    TriageConfig,
    TriageRecommendation,
)


class TestTicketInput:
    """Tests for ticket input model."""

    def test_ticket_input_required_fields(self):
        """Ticket input should require core fields."""
        ticket = TicketInput(
            ticket_id="TEST-123",
            project_key="TEST",
            title="Fix login bug",
            description="Users cannot login with SSO",
            issue_type="Bug",
        )

        assert ticket.ticket_id == "TEST-123"
        assert ticket.project_key == "TEST"
        assert ticket.title == "Fix login bug"
        assert ticket.issue_type == "Bug"

    def test_ticket_input_optional_fields(self):
        """Ticket input should accept optional fields."""
        ticket = TicketInput(
            ticket_id="TEST-456",
            project_key="TEST",
            title="Add feature",
            description="New feature request",
            issue_type="Story",
            priority="High",
            labels=["frontend", "urgent"],
            components=["auth"],
        )

        assert ticket.issue_type == "Story"
        assert ticket.priority == "High"
        assert "frontend" in ticket.labels
        assert "auth" in ticket.components


class TestTriageEngine:
    """Tests for triage engine."""

    @pytest.fixture
    def engine(self):
        """Create triage engine fixture."""
        return TriageEngine()

    @pytest.fixture
    def sample_ticket(self):
        """Create sample ticket fixture."""
        return TicketInput(
            ticket_id="TEST-123",
            project_key="TEST",
            title="Fix NullPointerException in UserService",
            description="""
            When calling getUserById with an invalid ID, the service throws
            a NullPointerException instead of returning Optional.empty().

            Steps to reproduce:
            1. Call UserService.getUserById(-1)
            2. Observe NPE thrown

            Expected: Return Optional.empty()
            Actual: NPE thrown

            Stack trace:
            java.lang.NullPointerException
                at UserService.getUserById(UserService.java:45)
            """,
            issue_type="Bug",
            priority="High",
            labels=["backend", "critical"],
            components=["user-service"],
        )

    @pytest.fixture
    def sample_analysis(self):
        """Create sample ticket analysis fixture."""
        return TicketAnalysis(
            category=TicketCategory.BUG_FIX,
            priority=TicketPriority.HIGH,
            complexity=ComplexityLevel.SIMPLE,
            problem_summary="NPE when invalid ID passed to getUserById",
            technologies_involved=["Java", "Spring"],
            has_clear_requirements=True,
            acceptance_criteria=["Should return Optional.empty()"],
            extraction_confidence=0.92,
        )

    def test_engine_initialization(self, engine):
        """Engine should initialize with default config."""
        assert engine.config is not None
        assert isinstance(engine.config, TriageConfig)

    def test_engine_custom_config(self):
        """Engine should accept custom config."""
        custom_config = TriageConfig(
            weight_description_quality=0.30,
            auto_threshold=90,
        )
        engine = TriageEngine(config=custom_config)

        assert engine.config.weight_description_quality == 0.30
        assert engine.config.auto_threshold == 90

    @pytest.mark.asyncio
    async def test_triage_returns_result(self, engine, sample_ticket, sample_analysis):
        """Triage should return a result object."""
        with patch.object(engine, "analyze_ticket", new_callable=AsyncMock) as mock_analyze:
            mock_analyze.return_value = sample_analysis

            result = await engine.triage(
                ticket=sample_ticket,
                organization_id=uuid4(),
            )

            assert result is not None
            assert result.ticket_id == "TEST-123"
            assert result.overall_score >= 0
            assert result.overall_score <= 100

    @pytest.mark.asyncio
    async def test_triage_calculates_score(self, engine, sample_ticket, sample_analysis):
        """Triage should calculate weighted score."""
        with patch.object(engine, "analyze_ticket", new_callable=AsyncMock) as mock_analyze:
            mock_analyze.return_value = sample_analysis

            result = await engine.triage(
                ticket=sample_ticket,
                organization_id=uuid4(),
            )

            # Score should be based on weighted factors
            assert len(result.score_breakdown) > 0
            assert all(s.weight > 0 for s in result.score_breakdown)

    @pytest.mark.asyncio
    async def test_triage_determines_recommendation(self, engine, sample_ticket, sample_analysis):
        """Triage should determine appropriate recommendation."""
        with patch.object(engine, "analyze_ticket", new_callable=AsyncMock) as mock_analyze:
            mock_analyze.return_value = sample_analysis

            result = await engine.triage(
                ticket=sample_ticket,
                organization_id=uuid4(),
            )

            assert result.recommendation in list(TriageRecommendation)

    @pytest.mark.asyncio
    async def test_triage_assesses_automation_readiness(
        self, engine, sample_ticket, sample_analysis
    ):
        """Triage should assess if ticket is automation-ready."""
        with patch.object(engine, "analyze_ticket", new_callable=AsyncMock) as mock_analyze:
            mock_analyze.return_value = sample_analysis

            result = await engine.triage(
                ticket=sample_ticket,
                organization_id=uuid4(),
            )

            assert isinstance(result.automation_ready, bool)

    @pytest.mark.asyncio
    async def test_triage_tracks_processing_time(self, engine, sample_ticket, sample_analysis):
        """Triage should track processing time."""
        with patch.object(engine, "analyze_ticket", new_callable=AsyncMock) as mock_analyze:
            mock_analyze.return_value = sample_analysis

            result = await engine.triage(
                ticket=sample_ticket,
                organization_id=uuid4(),
            )

            assert result.processing_time_ms >= 0


class TestTriageScoring:
    """Tests for triage scoring logic."""

    @pytest.fixture
    def engine(self):
        """Create triage engine fixture."""
        return TriageEngine()

    def test_description_quality_score_high(self, engine):
        """Good description should score high."""
        analysis = TicketAnalysis(
            category=TicketCategory.BUG_FIX,
            priority=TicketPriority.HIGH,
            complexity=ComplexityLevel.SIMPLE,
            problem_summary="Clear problem with reproduction steps and expected behavior",
            has_clear_requirements=True,
            acceptance_criteria=["Expected result", "Actual result"],
            reproduction_steps=["Step 1", "Step 2", "Step 3"],
            expected_behavior="User logged in",
            actual_behavior="Error message shown",
            extraction_confidence=0.95,
        )

        score = engine._score_description_quality(analysis)
        assert score.score >= 70  # Good description

    def test_description_quality_score_low(self, engine):
        """Poor description should score low."""
        analysis = TicketAnalysis(
            category=TicketCategory.UNKNOWN,
            priority=TicketPriority.NONE,
            complexity=ComplexityLevel.MODERATE,
            problem_summary="it doesn't work",
            has_clear_requirements=False,
            extraction_confidence=0.3,
        )

        score = engine._score_description_quality(analysis)
        assert score.score <= 50  # Poor description

    def test_acceptance_criteria_score_present(self, engine):
        """Ticket with acceptance criteria should score high."""
        analysis = TicketAnalysis(
            category=TicketCategory.FEATURE,
            priority=TicketPriority.MEDIUM,
            complexity=ComplexityLevel.MODERATE,
            problem_summary="Add logout button to header",
            has_clear_requirements=True,
            acceptance_criteria=[
                "Logout button visible in header",
                "Clicking button ends session",
                "User redirected to login page",
                "Session cookie cleared",
            ],
            test_requirements=["Unit test for logout", "E2E test"],
            extraction_confidence=0.9,
        )

        score = engine._score_acceptance_criteria(analysis)
        assert score.score >= 70

    def test_acceptance_criteria_score_absent(self, engine):
        """Ticket without acceptance criteria should score low."""
        analysis = TicketAnalysis(
            category=TicketCategory.FEATURE,
            priority=TicketPriority.LOW,
            complexity=ComplexityLevel.MODERATE,
            problem_summary="We need this feature",
            has_clear_requirements=False,
            extraction_confidence=0.5,
        )

        score = engine._score_acceptance_criteria(analysis)
        assert score.score <= 40

    def test_complexity_score_simple(self, engine):
        """Simple ticket should score high."""
        analysis = TicketAnalysis(
            category=TicketCategory.BUG_FIX,
            priority=TicketPriority.MEDIUM,
            complexity=ComplexityLevel.SIMPLE,
            problem_summary="Simple fix",
            has_clear_requirements=True,
            extraction_confidence=0.8,
        )

        score = engine._score_complexity(analysis)
        assert score.score >= 70

    def test_complexity_score_complex(self, engine):
        """Complex ticket should score low."""
        analysis = TicketAnalysis(
            category=TicketCategory.FEATURE,
            priority=TicketPriority.HIGH,
            complexity=ComplexityLevel.VERY_COMPLEX,
            problem_summary="Complex multi-system refactor",
            has_clear_requirements=True,
            extraction_confidence=0.7,
        )

        score = engine._score_complexity(analysis)
        assert score.score <= 40


class TestTriageRecommendationLogic:
    """Tests for recommendation determination logic."""

    @pytest.fixture
    def engine(self):
        """Create triage engine fixture."""
        return TriageEngine()

    def test_high_score_low_risk_recommends_auto(self, engine):
        """High score with low risk should recommend auto."""
        analysis = TicketAnalysis(
            category=TicketCategory.BUG_FIX,
            priority=TicketPriority.MEDIUM,
            complexity=ComplexityLevel.SIMPLE,
            problem_summary="Simple bug fix",
            has_clear_requirements=True,
            extraction_confidence=0.9,
        )

        recommendation = engine._get_recommendation(
            score=85,
            risk=RiskLevel.LOW,
            analysis=analysis,
            blockers=[],
        )

        assert recommendation == TriageRecommendation.AUTO

    def test_medium_score_recommends_review(self, engine):
        """Medium score should recommend review."""
        analysis = TicketAnalysis(
            category=TicketCategory.ENHANCEMENT,
            priority=TicketPriority.MEDIUM,
            complexity=ComplexityLevel.MODERATE,
            problem_summary="Enhancement",
            has_clear_requirements=True,
            extraction_confidence=0.8,
        )

        recommendation = engine._get_recommendation(
            score=65,
            risk=RiskLevel.LOW,
            analysis=analysis,
            blockers=[],
        )

        assert recommendation == TriageRecommendation.REVIEW

    def test_low_score_recommends_assist(self, engine):
        """Low score with simple complexity should recommend assist."""
        analysis = TicketAnalysis(
            category=TicketCategory.FEATURE,
            priority=TicketPriority.MEDIUM,
            complexity=ComplexityLevel.SIMPLE,  # Simple complexity to avoid complexity override
            problem_summary="Feature request",
            has_clear_requirements=False,
            extraction_confidence=0.6,
        )

        recommendation = engine._get_recommendation(
            score=45,  # Between assist (40) and review (60) threshold
            risk=RiskLevel.LOW,
            analysis=analysis,
            blockers=[],
        )

        assert recommendation == TriageRecommendation.ASSIST

    def test_very_low_score_recommends_manual(self, engine):
        """Very low score should recommend manual."""
        analysis = TicketAnalysis(
            category=TicketCategory.REFACTOR,
            priority=TicketPriority.LOW,
            complexity=ComplexityLevel.COMPLEX,
            problem_summary="Complex refactor",
            has_clear_requirements=False,
            extraction_confidence=0.4,
        )

        recommendation = engine._get_recommendation(
            score=25,
            risk=RiskLevel.MEDIUM,
            analysis=analysis,
            blockers=["Unclear requirements"],
        )

        assert recommendation == TriageRecommendation.MANUAL

    def test_high_risk_overrides_score(self, engine):
        """High risk should override high score."""
        analysis = TicketAnalysis(
            category=TicketCategory.SECURITY,
            priority=TicketPriority.CRITICAL,
            complexity=ComplexityLevel.SIMPLE,
            problem_summary="Security fix",
            security_concerns=["Potential vulnerability"],
            has_clear_requirements=True,
            extraction_confidence=0.9,
        )

        recommendation = engine._get_recommendation(
            score=90,
            risk=RiskLevel.HIGH,
            analysis=analysis,
            blockers=[],
        )

        # Should not be AUTO due to high risk
        assert recommendation != TriageRecommendation.AUTO

    def test_security_category_requires_review(self, engine):
        """Security tickets should always require review."""
        analysis = TicketAnalysis(
            category=TicketCategory.SECURITY,
            priority=TicketPriority.HIGH,
            complexity=ComplexityLevel.SIMPLE,
            problem_summary="Security vulnerability fix",
            security_concerns=["XSS vulnerability"],
            has_clear_requirements=True,
            extraction_confidence=0.95,
        )

        recommendation = engine._get_recommendation(
            score=95,
            risk=RiskLevel.LOW,
            analysis=analysis,
            blockers=[],
        )

        # Security is excluded from auto by default config
        # Should at minimum require review or higher human involvement
        assert recommendation in [
            TriageRecommendation.REVIEW,
            TriageRecommendation.ASSIST,
            TriageRecommendation.MANUAL,
            TriageRecommendation.ESCALATE,
        ]

    def test_complex_ticket_limits_automation(self, engine):
        """Very complex tickets should limit automation."""
        analysis = TicketAnalysis(
            category=TicketCategory.FEATURE,
            priority=TicketPriority.MEDIUM,
            complexity=ComplexityLevel.VERY_COMPLEX,
            problem_summary="Complex feature",
            has_clear_requirements=True,
            extraction_confidence=0.8,
        )

        recommendation = engine._get_recommendation(
            score=85,
            risk=RiskLevel.LOW,
            analysis=analysis,
            blockers=[],
        )

        # Should not be AUTO due to complexity
        assert recommendation != TriageRecommendation.AUTO
