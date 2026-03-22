"""Tests for process_ticket_created worker task - agent dispatch logic."""

from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from jiraflow.triage.models import (
    ComplexityLevel,
    RiskLevel,
    TicketAnalysis,
    TicketCategory,
    TicketPriority,
    TriageRecommendation,
    TriageResult,
)


class TestProcessTicketCreatedAgentDispatch:
    """Tests for BLOCKER-002 Step 5: Queue agent task when triage score is high."""

    @pytest.fixture
    def high_score_triage_result(self):
        """Create triage result that should trigger agent dispatch."""
        analysis = TicketAnalysis(
            category=TicketCategory.BUG_FIX,
            priority=TicketPriority.HIGH,
            complexity=ComplexityLevel.SIMPLE,
            problem_summary="Simple bug fix with clear requirements",
            has_clear_requirements=True,
            extraction_confidence=0.9,
        )
        return TriageResult(
            ticket_id="TEST-123",
            organization_id=uuid4(),
            overall_score=85,  # Above threshold (75)
            recommendation=TriageRecommendation.AUTO,
            confidence=0.9,
            risk_level=RiskLevel.LOW,
            analysis=analysis,
            automation_ready=True,  # Key: automation ready
            automation_blockers=[],
            next_steps=["Create PR"],
        )

    @pytest.fixture
    def low_score_triage_result(self):
        """Create triage result that should NOT trigger agent dispatch."""
        analysis = TicketAnalysis(
            category=TicketCategory.FEATURE,
            priority=TicketPriority.MEDIUM,
            complexity=ComplexityLevel.COMPLEX,
            problem_summary="Complex feature with unclear requirements",
            has_clear_requirements=False,
            extraction_confidence=0.4,
        )
        return TriageResult(
            ticket_id="TEST-456",
            organization_id=uuid4(),
            overall_score=45,  # Below threshold
            recommendation=TriageRecommendation.MANUAL,
            confidence=0.4,
            risk_level=RiskLevel.HIGH,
            analysis=analysis,
            automation_ready=False,  # Key: not automation ready
            automation_blockers=["Unclear requirements", "High complexity"],
            next_steps=["Assign to developer"],
        )

    @pytest.fixture
    def mock_ticket(self):
        """Create mock ticket from database."""
        ticket = MagicMock()
        ticket.id = uuid4()
        ticket.jira_key = "TEST-123"
        ticket.project_key = "TEST"
        ticket.summary = "Fix NullPointerException in UserService"
        ticket.description = "Users get NPE when calling getUserById with null"
        ticket.issue_type = "Bug"
        ticket.priority = "High"
        ticket.organization_id = uuid4()
        return ticket

    @pytest.mark.asyncio
    async def test_high_score_triggers_agent_dispatch(self, mock_ticket, high_score_triage_result):
        """RED: Agent task should be queued when triage score >= 75 and automation_ready=True."""
        from jiraflow.worker.tasks import process_ticket_created

        # Patch where names are used, not where they're defined
        with patch("jiraflow.worker.tasks_impl.ticket_events.database") as mock_database:
            # Setup database mock
            mock_session = AsyncMock()
            mock_database.db.session.return_value.__aenter__.return_value = mock_session
            mock_database.db.session.return_value.__aexit__.return_value = None

            # Mock ticket fetch
            mock_result = MagicMock()
            mock_result.scalar_one_or_none.return_value = mock_ticket
            mock_session.execute.return_value = mock_result

            # Mock triage engine - patch where it's used
            with patch("jiraflow.worker.tasks_impl.ticket_events.TriageEngine") as mock_engine_class:
                mock_engine = MagicMock()
                mock_engine_class.return_value = mock_engine
                mock_engine.triage = AsyncMock(return_value=high_score_triage_result)

                # Mock ARQ pool for queueing - get_pool is async
                mock_pool = AsyncMock()
                mock_pool.enqueue_job = AsyncMock()

                with patch("jiraflow.worker.queue.get_pool", new=AsyncMock(return_value=mock_pool)):
                    result = await process_ticket_created(ctx={}, ticket_id=str(mock_ticket.id))

                    # Assert agent task was queued
                    mock_pool.enqueue_job.assert_called_once()
                    call_args = mock_pool.enqueue_job.call_args

                    # Verify the correct task was queued
                    assert call_args[0][0] == "run_autonomous_agent"
                    assert call_args[1]["ticket_id"] == str(mock_ticket.id)
                    assert call_args[1]["organization_id"] == str(mock_ticket.organization_id)

                    # Assert result indicates dispatch
                    assert result["status"] == "success"
                    assert result["automation_ready"] is True

    @pytest.mark.asyncio
    async def test_low_score_does_not_trigger_agent_dispatch(
        self, mock_ticket, low_score_triage_result
    ):
        """Agent task should NOT be queued when triage score < 75 or automation_ready=False."""
        from jiraflow.worker.tasks import process_ticket_created

        with patch("jiraflow.worker.tasks_impl.ticket_events.database") as mock_database:
            mock_session = AsyncMock()
            mock_database.db.session.return_value.__aenter__.return_value = mock_session
            mock_database.db.session.return_value.__aexit__.return_value = None

            mock_result = MagicMock()
            mock_result.scalar_one_or_none.return_value = mock_ticket
            mock_session.execute.return_value = mock_result

            with patch("jiraflow.worker.tasks_impl.ticket_events.TriageEngine") as mock_engine_class:
                mock_engine = MagicMock()
                mock_engine_class.return_value = mock_engine
                mock_engine.triage = AsyncMock(return_value=low_score_triage_result)

                mock_pool = AsyncMock()
                mock_pool.enqueue_job = AsyncMock()

                with patch("jiraflow.worker.queue.get_pool", new=AsyncMock(return_value=mock_pool)):
                    result = await process_ticket_created(ctx={}, ticket_id=str(mock_ticket.id))

                    # Assert agent task was NOT queued
                    mock_pool.enqueue_job.assert_not_called()

                    # Assert result indicates no dispatch
                    assert result["status"] == "success"
                    assert result["automation_ready"] is False

    @pytest.mark.asyncio
    async def test_agent_dispatch_graceful_degradation_on_queue_failure(
        self, mock_ticket, high_score_triage_result
    ):
        """If agent queueing fails, should log error but not fail triage."""
        from jiraflow.worker.tasks import process_ticket_created

        with patch("jiraflow.worker.tasks_impl.ticket_events.database") as mock_database:
            mock_session = AsyncMock()
            mock_database.db.session.return_value.__aenter__.return_value = mock_session
            mock_database.db.session.return_value.__aexit__.return_value = None

            mock_result = MagicMock()
            mock_result.scalar_one_or_none.return_value = mock_ticket
            mock_session.execute.return_value = mock_result

            with patch("jiraflow.worker.tasks_impl.ticket_events.TriageEngine") as mock_engine_class:
                mock_engine = MagicMock()
                mock_engine_class.return_value = mock_engine
                mock_engine.triage = AsyncMock(return_value=high_score_triage_result)

                # Mock queue failure
                mock_pool = AsyncMock()
                mock_pool.enqueue_job = AsyncMock(side_effect=Exception("Queue unavailable"))

                with patch("jiraflow.worker.queue.get_pool", new=AsyncMock(return_value=mock_pool)):
                    result = await process_ticket_created(ctx={}, ticket_id=str(mock_ticket.id))

                    # Triage should still succeed
                    assert result["status"] == "success"
                    assert result["score"] == 85
                    assert result["automation_ready"] is True

    @pytest.mark.asyncio
    async def test_should_auto_dispatch_logic(self):
        """Test the TriageResult.should_auto_dispatch() logic directly."""
        from jiraflow.triage.models import TriageResult

        # Score 85, AUTO, automation_ready=True -> Should dispatch
        result1 = TriageResult(
            ticket_id="TEST-1",
            organization_id=uuid4(),
            overall_score=85,
            recommendation=TriageRecommendation.AUTO,
            confidence=0.9,
            automation_ready=True,
            automation_blockers=[],
            analysis=TicketAnalysis(
                category=TicketCategory.BUG_FIX,
                priority=TicketPriority.HIGH,
                complexity=ComplexityLevel.SIMPLE,
                problem_summary="Test",
                has_clear_requirements=True,
                extraction_confidence=0.9,
            ),
            risk_level=RiskLevel.LOW,
        )
        assert result1.should_auto_dispatch() is True

        # Score 75, REVIEW, automation_ready=True -> Should dispatch (at threshold)
        result2 = TriageResult(
            ticket_id="TEST-2",
            organization_id=uuid4(),
            overall_score=75,
            recommendation=TriageRecommendation.REVIEW,
            confidence=0.8,
            automation_ready=True,
            automation_blockers=[],
            analysis=TicketAnalysis(
                category=TicketCategory.BUG_FIX,
                priority=TicketPriority.MEDIUM,
                complexity=ComplexityLevel.SIMPLE,
                problem_summary="Test",
                has_clear_requirements=True,
                extraction_confidence=0.8,
            ),
            risk_level=RiskLevel.LOW,
        )
        assert result2.should_auto_dispatch() is True

        # Score 69, AUTO, automation_ready=True -> Should NOT dispatch (below threshold)
        result3 = TriageResult(
            ticket_id="TEST-3",
            organization_id=uuid4(),
            overall_score=69,
            recommendation=TriageRecommendation.AUTO,
            confidence=0.7,
            automation_ready=True,
            automation_blockers=[],
            analysis=TicketAnalysis(
                category=TicketCategory.BUG_FIX,
                priority=TicketPriority.MEDIUM,
                complexity=ComplexityLevel.MODERATE,
                problem_summary="Test",
                has_clear_requirements=True,
                extraction_confidence=0.7,
            ),
            risk_level=RiskLevel.MEDIUM,
        )
        assert result3.should_auto_dispatch() is False

        # Score 85, MANUAL, automation_ready=False -> Should NOT dispatch
        result4 = TriageResult(
            ticket_id="TEST-4",
            organization_id=uuid4(),
            overall_score=85,
            recommendation=TriageRecommendation.MANUAL,
            confidence=0.5,
            automation_ready=False,
            automation_blockers=["Unclear requirements"],
            analysis=TicketAnalysis(
                category=TicketCategory.FEATURE,
                priority=TicketPriority.HIGH,
                complexity=ComplexityLevel.COMPLEX,
                problem_summary="Test",
                has_clear_requirements=False,
                extraction_confidence=0.5,
            ),
            risk_level=RiskLevel.HIGH,
        )
        assert result4.should_auto_dispatch() is False
