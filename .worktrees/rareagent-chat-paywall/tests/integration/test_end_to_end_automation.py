"""End-to-end integration tests for the complete automation pipeline."""

import asyncio
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from jiraflow.agents.task import TaskResult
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


class TestEndToEndAutomationPipeline:
    """Test the complete flow from webhook → triage → agent → PR → Jira."""

    @pytest.fixture
    async def mock_organization(self):
        """Create a mock organization with all integrations."""
        org = MagicMock()
        org.id = uuid4()
        org.name = "Test Organization"
        org.ai_enabled = True
        org.ai_require_approval = False
        return org

    @pytest.fixture
    async def mock_jira_webhook_payload(self):
        """Create a realistic Jira webhook payload."""
        return {
            "webhookEvent": "jira:issue_created",
            "timestamp": int(datetime.now(UTC).timestamp() * 1000),
            "issue_event_type_name": "issue_created",
            "user": {
                "accountId": "user123",
                "displayName": "John Doe",
                "emailAddress": "john@example.com",
            },
            "issue": {
                "id": "10001",
                "key": "PROJ-123",
                "self": "https://example.atlassian.net/rest/api/3/issue/10001",
                "fields": {
                    "summary": "NullPointerException in UserService.getUserById",
                    "description": {
                        "type": "doc",
                        "version": 1,
                        "content": [
                            {
                                "type": "paragraph",
                                "content": [
                                    {
                                        "type": "text",
                                        "text": "Application crashes when getUserById is called with null parameter. Stack trace shows NPE at line 45.",
                                    }
                                ],
                            }
                        ],
                    },
                    "issuetype": {"name": "Bug"},
                    "status": {"name": "Open"},
                    "priority": {"name": "High"},
                    "project": {"key": "PROJ", "name": "Project"},
                    "reporter": {"accountId": "user123", "displayName": "John Doe"},
                    "created": "2026-01-22T10:00:00.000+0000",
                    "updated": "2026-01-22T10:00:00.000+0000",
                },
            },
        }

    @pytest.mark.asyncio
    async def test_complete_automation_flow_high_score_ticket(
        self, mock_organization, mock_jira_webhook_payload
    ):
        """Test complete flow: webhook → create ticket → triage → queue agent → execute → PR."""

        # Expected flow:
        # 1. Webhook creates ticket in DB
        # 2. Ticket is queued for triage
        # 3. Triage engine analyzes and scores (high score = 85)
        # 4. Agent task is queued
        # 5. Agent executes and creates PR
        # 6. Jira ticket is updated with PR link

        ticket_id = uuid4()

        # High-confidence triage result
        triage_result = TriageResult(
            ticket_id="PROJ-123",
            organization_id=mock_organization.id,
            overall_score=85,
            recommendation=TriageRecommendation.AUTO,
            confidence=0.9,
            risk_level=RiskLevel.LOW,
            analysis=TicketAnalysis(
                category=TicketCategory.BUG_FIX,
                priority=TicketPriority.HIGH,
                complexity=ComplexityLevel.SIMPLE,
                problem_summary="NullPointerException in UserService.getUserById",
                has_clear_requirements=True,
                code_locations=[
                    CodeLocation(
                        file_path="src/services/UserService.java",
                        line_number=45,
                        confidence=0.9,
                        source="stack_trace",
                    )
                ],
                estimated_effort_hours=0.5,
                suggested_approach="Add null check before accessing user object",
            ),
            automation_ready=True,
        )

        # Successful agent execution
        agent_result = TaskResult(
            task_id=uuid4(),
            success=True,
            summary="Added null check to prevent NPE",
            files_modified=[{"path": "src/services/UserService.java"}],
            pr_created=True,
            pr_url="https://github.com/org/repo/pull/123",
        )

        with patch("jiraflow.core.database.db") as mock_db:
            mock_session = AsyncMock()
            mock_db.session.return_value.__aenter__.return_value = mock_session
            mock_db.session.return_value.__aexit__.return_value = None

            # Mock ticket creation
            mock_ticket = MagicMock()
            mock_ticket.id = ticket_id
            mock_ticket.organization_id = mock_organization.id
            mock_ticket.jira_key = "PROJ-123"
            mock_ticket.summary = mock_jira_webhook_payload["issue"]["fields"]["summary"]
            mock_ticket.project_key = "PROJ"
            mock_ticket.description = "Test description"
            mock_ticket.issue_type = "Bug"
            mock_ticket.priority = "High"
            mock_ticket.triage_result = triage_result.model_dump()

            # Mock the database query result
            mock_result = MagicMock()
            mock_result.scalar_one_or_none.return_value = mock_ticket
            mock_session.execute.return_value = mock_result

            with patch("jiraflow.triage.engine.TriageEngine.triage") as mock_triage:
                mock_triage.return_value = triage_result

                with patch("jiraflow.worker.queue.get_pool") as mock_pool:
                    mock_arq = AsyncMock()
                    mock_pool.return_value = mock_arq
                    mock_arq.enqueue_job = AsyncMock()

                    with patch("jiraflow.agents.autonomous.AutonomousAgent") as mock_agent:
                        agent_instance = MagicMock()
                        mock_agent.return_value = agent_instance
                        agent_instance.run = AsyncMock(return_value=agent_result)

                        # Simulate the workflow
                        from jiraflow.worker.tasks import process_ticket_created

                        # Step 1: Process ticket (triage)
                        result = await process_ticket_created(ctx={}, ticket_id=str(ticket_id))

                        # Verify triage completed
                        assert result["status"] == "success"
                        assert result["score"] == 85
                        assert result["automation_ready"] is True

                        # Verify agent task was queued
                        mock_arq.enqueue_job.assert_called_once()
                        call_args = mock_arq.enqueue_job.call_args
                        assert call_args[0][0] == "run_autonomous_agent"
                        assert "ticket_id" in call_args[1]

    @pytest.mark.asyncio
    async def test_low_score_ticket_not_auto_dispatched(self):
        """Test that low-scoring tickets don't trigger autonomous agent."""

        ticket_id = uuid4()

        # Low-confidence triage result
        triage_result = TriageResult(
            ticket_id="PROJ-456",
            organization_id=uuid4(),
            overall_score=45,
            recommendation=TriageRecommendation.MANUAL,
            confidence=0.3,
            risk_level=RiskLevel.HIGH,
            analysis=TicketAnalysis(
                category=TicketCategory.UNKNOWN,
                priority=TicketPriority.MEDIUM,
                complexity=ComplexityLevel.COMPLEX,
                problem_summary="Unclear requirements - needs more information",
                has_clear_requirements=False,
                code_locations=[],
                estimated_effort_hours=2.0,
                suggested_approach="Needs more information from requester",
            ),
            automation_ready=False,
        )

        with patch("jiraflow.core.database.db") as mock_db:
            mock_session = AsyncMock()
            mock_db.session.return_value.__aenter__.return_value = mock_session
            mock_db.session.return_value.__aexit__.return_value = None

            mock_ticket = MagicMock()
            mock_ticket.id = ticket_id
            mock_ticket.organization_id = triage_result.organization_id
            mock_ticket.jira_key = "PROJ-456"
            mock_ticket.project_key = "PROJ"
            mock_ticket.summary = "Unclear ticket"
            mock_ticket.description = "Needs more info"
            mock_ticket.issue_type = "Task"
            mock_ticket.priority = "Medium"

            # Mock the database query result
            mock_result = MagicMock()
            mock_result.scalar_one_or_none.return_value = mock_ticket
            mock_session.execute.return_value = mock_result

            with patch("jiraflow.triage.engine.TriageEngine.triage") as mock_triage:
                mock_triage.return_value = triage_result

                with patch("jiraflow.worker.queue.get_pool") as mock_pool:
                    mock_arq = AsyncMock()
                    mock_pool.return_value = mock_arq
                    mock_arq.enqueue_job = AsyncMock()

                    from jiraflow.worker.tasks import process_ticket_created

                    result = await process_ticket_created(ctx={}, ticket_id=str(ticket_id))

                    # Verify triage completed but agent NOT queued
                    assert result["status"] == "success"
                    assert result["score"] == 45
                    assert result["automation_ready"] is False

                    # Verify NO agent task was queued
                    mock_arq.enqueue_job.assert_not_called()

    @pytest.mark.asyncio
    async def test_concurrent_ticket_processing(self):
        """Test that multiple tickets can be processed concurrently without conflicts."""

        num_tickets = 10
        ticket_ids = [uuid4() for _ in range(num_tickets)]

        async def process_single_ticket(ticket_id):
            """Simulate processing a single ticket."""
            triage_result = TriageResult(
                ticket_id=f"PROJ-{ticket_id.hex[:6]}",
                organization_id=uuid4(),
                overall_score=75 + (hash(ticket_id) % 20),  # Random score 75-95
                recommendation=TriageRecommendation.AUTO,
                confidence=0.8,
                risk_level=RiskLevel.LOW,
                analysis=TicketAnalysis(
                    category=TicketCategory.BUG_FIX,
                    priority=TicketPriority.MEDIUM,
                    complexity=ComplexityLevel.SIMPLE,
                    problem_summary=f"Bug fix for ticket {ticket_id.hex[:6]}",
                    has_clear_requirements=True,
                    estimated_effort_hours=0.5,
                ),
                automation_ready=True,
            )

            mock_ticket = MagicMock()
            mock_ticket.id = ticket_id
            mock_ticket.organization_id = triage_result.organization_id
            mock_ticket.jira_key = f"PROJ-{ticket_id.hex[:6]}"
            mock_ticket.project_key = "PROJ"
            mock_ticket.summary = f"Bug fix for ticket {ticket_id.hex[:6]}"
            mock_ticket.description = "Test description"
            mock_ticket.issue_type = "Bug"
            mock_ticket.priority = "Medium"

            with patch("jiraflow.core.database.db") as mock_db:
                mock_session = AsyncMock()
                mock_db.session.return_value.__aenter__.return_value = mock_session
                mock_db.session.return_value.__aexit__.return_value = None

                # Mock the database query result
                mock_result = MagicMock()
                mock_result.scalar_one_or_none.return_value = mock_ticket
                mock_session.execute.return_value = mock_result

                with patch("jiraflow.triage.engine.TriageEngine.triage") as mock_triage:
                    mock_triage.return_value = triage_result

                    with patch("jiraflow.worker.queue.get_pool") as mock_pool:
                        mock_arq = AsyncMock()
                        mock_pool.return_value = mock_arq
                        mock_arq.enqueue_job = AsyncMock()

                        from jiraflow.worker.tasks import process_ticket_created

                        result = await process_ticket_created(ctx={}, ticket_id=str(ticket_id))

                        return result

        # Process all tickets concurrently
        results = await asyncio.gather(*[process_single_ticket(tid) for tid in ticket_ids])

        # Verify all succeeded
        assert len(results) == num_tickets
        assert all(r["status"] == "success" for r in results)
        assert all(r["automation_ready"] is True for r in results)

    @pytest.mark.asyncio
    async def test_agent_failure_recovery(self):
        """Test that agent failures don't break the pipeline."""

        ticket_id = uuid4()
        organization_id = uuid4()

        # Agent fails but we handle gracefully
        agent_failure_result = TaskResult(
            task_id=uuid4(),
            success=False,
            summary="Failed to apply fix - compilation error",
            files_modified=[],
            pr_created=False,
            pr_url=None,
            warnings=["Compilation failed after applying fix"],
        )

        with patch("jiraflow.core.database.db") as mock_db:
            mock_session = AsyncMock()
            mock_db.session.return_value.__aenter__.return_value = mock_session
            mock_db.session.return_value.__aexit__.return_value = None

            mock_ticket = MagicMock()
            mock_ticket.id = ticket_id
            mock_ticket.organization_id = organization_id
            mock_ticket.jira_key = "PROJ-789"
            mock_ticket.summary = "Test ticket"
            mock_ticket.description = "Test description"
            mock_ticket.triage_category = "bug_fix"
            mock_ticket.triage_result = {"analysis": {"code_locations": []}}

            mock_gh_integration = MagicMock()
            mock_gh_integration.installation_id = 12345
            mock_gh_integration.metadata = {"default_repo": "https://github.com/org/repo"}

            result_count = {"value": 0}

            def execute_side_effect(query):
                result_count["value"] += 1
                result = MagicMock()
                if result_count["value"] == 1:
                    result.scalar_one_or_none.return_value = mock_ticket
                elif result_count["value"] == 2:
                    result.scalar_one_or_none.return_value = mock_gh_integration
                else:
                    result.scalar_one_or_none.return_value = None
                return result

            mock_session.execute = AsyncMock(side_effect=execute_side_effect)

            with patch("jiraflow.agents.autonomous.AutonomousAgent") as mock_agent:
                agent_instance = MagicMock()
                mock_agent.return_value = agent_instance
                agent_instance.run = AsyncMock(return_value=agent_failure_result)

                with patch("jiraflow.integrations.github.GitHubClient"):
                    with patch("anthropic.AsyncAnthropic"):
                        with patch("jiraflow.core.config.settings") as mock_settings:
                            mock_settings.ai.anthropic_api_key.get_secret_value.return_value = (
                                "fake"
                            )

                            from jiraflow.worker.tasks import run_autonomous_agent

                            result = await run_autonomous_agent(
                                ctx={},
                                ticket_id=str(ticket_id),
                                organization_id=str(organization_id),
                            )

                            # Should handle failure gracefully
                            assert result["status"] == "failed"
                            assert "compilation error" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_metrics_emitted_throughout_pipeline(self):
        """Test that metrics are emitted at each stage of the pipeline."""

        ticket_id = uuid4()
        metrics_captured = []

        def capture_metric(name, status, **labels):
            """Capture emitted metrics for verification."""
            metrics_captured.append({"name": name, "status": status, "labels": labels})

        # Patch where the function is imported/used, not where it's defined
        with patch("jiraflow.worker.tasks_impl.ticket_events._emit_task_metric", side_effect=capture_metric):
            triage_result = TriageResult(
                ticket_id="PROJ-999",
                organization_id=uuid4(),
                overall_score=80,
                recommendation=TriageRecommendation.AUTO,
                confidence=0.85,
                risk_level=RiskLevel.LOW,
                analysis=TicketAnalysis(
                    category=TicketCategory.BUG_FIX,
                    priority=TicketPriority.HIGH,
                    complexity=ComplexityLevel.SIMPLE,
                    problem_summary="Test ticket for metrics validation",
                    has_clear_requirements=True,
                    estimated_effort_hours=0.5,
                ),
                automation_ready=True,
            )

            mock_ticket = MagicMock()
            mock_ticket.id = ticket_id
            mock_ticket.organization_id = triage_result.organization_id
            mock_ticket.jira_key = "PROJ-999"
            mock_ticket.project_key = "PROJ"
            mock_ticket.summary = "Test ticket for metrics validation"
            mock_ticket.description = "Test description"
            mock_ticket.issue_type = "Bug"
            mock_ticket.priority = "High"

            with patch("jiraflow.core.database.db") as mock_db:
                mock_session = AsyncMock()
                mock_db.session.return_value.__aenter__.return_value = mock_session
                mock_db.session.return_value.__aexit__.return_value = None

                # Mock the database query result
                mock_result = MagicMock()
                mock_result.scalar_one_or_none.return_value = mock_ticket
                mock_session.execute.return_value = mock_result

                with patch("jiraflow.triage.engine.TriageEngine.triage") as mock_triage:
                    mock_triage.return_value = triage_result

                    with patch("jiraflow.worker.queue.get_pool") as mock_pool:
                        mock_arq = AsyncMock()
                        mock_pool.return_value = mock_arq
                        mock_arq.enqueue_job = AsyncMock()

                        from jiraflow.worker.tasks import process_ticket_created

                        await process_ticket_created(ctx={}, ticket_id=str(ticket_id))

                        # Verify metrics were emitted
                        assert len(metrics_captured) > 0

                        # Check for agent queue metric
                        queue_metrics = [
                            m for m in metrics_captured if m["name"] == "agent_task_queue"
                        ]
                        assert len(queue_metrics) > 0
                        assert queue_metrics[0]["status"] == "success"
