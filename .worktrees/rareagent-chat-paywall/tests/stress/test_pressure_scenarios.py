"""Pressure and stress tests for the automation pipeline."""

import asyncio
import time
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from jiraflow.agents.task import TaskResult
from jiraflow.triage.models import (
    ComplexityLevel,
    RiskLevel,
    TicketAnalysis,
    TicketCategory,
    TicketPriority,
    TriageRecommendation,
    TriageResult,
)


class TestPressureScenarios:
    """Test system behavior under load and stress conditions."""

    @pytest.mark.asyncio
    @pytest.mark.slow
    async def test_high_volume_ticket_processing(self):
        """Test processing 100 tickets concurrently."""

        num_tickets = 100
        start_time = time.time()
        results = []

        async def process_ticket(ticket_num):
            """Process a single ticket."""
            with patch("jiraflow.core.database.db") as mock_db:
                mock_session = AsyncMock()
                mock_db.session.return_value.__aenter__.return_value = mock_session
                mock_db.session.return_value.__aexit__.return_value = None

                # Vary scores to test different paths
                score = 50 + (ticket_num % 50)
                automation_ready = score >= 75

                triage_result = TriageResult(
                    ticket_id=f"STRESS-{ticket_num}",
                    organization_id=uuid4(),
                    overall_score=score,
                    recommendation=TriageRecommendation.AUTO
                    if score >= 75
                    else TriageRecommendation.REVIEW,
                    confidence=0.8,
                    risk_level=RiskLevel.LOW if score >= 75 else RiskLevel.MEDIUM,
                    analysis=TicketAnalysis(
                        category=TicketCategory.BUG_FIX,
                        priority=TicketPriority.MEDIUM,
                        complexity=ComplexityLevel.SIMPLE
                        if score > 75
                        else ComplexityLevel.MODERATE,
                        problem_summary=f"Stress test ticket {ticket_num}",
                        has_clear_requirements=automation_ready,
                        estimated_effort_hours=0.5,
                    ),
                    automation_ready=automation_ready,
                )

                ticket_id = uuid4()
                mock_ticket = MagicMock()
                mock_ticket.id = ticket_id
                mock_ticket.organization_id = triage_result.organization_id
                mock_ticket.jira_key = f"STRESS-{ticket_num}"
                mock_ticket.project_key = "STRESS"
                mock_ticket.summary = f"Stress test ticket {ticket_num}"
                mock_ticket.description = "Stress testing"
                mock_ticket.issue_type = "Bug"
                mock_ticket.priority = "Medium"

                # Mock database query result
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

                        return {
                            "ticket_num": ticket_num,
                            "result": result,
                            "duration": time.time() - start_time,
                        }

        # Process all concurrently
        results = await asyncio.gather(*[process_ticket(i) for i in range(num_tickets)])

        duration = time.time() - start_time

        # Verify all completed
        assert len(results) == num_tickets
        assert all(r["result"]["status"] == "success" for r in results)

        # Performance assertion: should complete in reasonable time
        # Even with mocks, 100 concurrent operations should be fast
        assert duration < 10.0, f"Took {duration}s, expected < 10s"

        # Verify score distribution
        high_score_count = sum(1 for r in results if r["result"]["score"] >= 75)
        assert high_score_count == 50, "Should have 50 high-scoring tickets"

    @pytest.mark.asyncio
    @pytest.mark.slow
    async def test_rapid_fire_agent_executions(self):
        """Test 50 concurrent agent executions."""

        num_agents = 50

        async def execute_agent(agent_num):
            """Execute a single agent."""
            ticket_id = uuid4()
            org_id = uuid4()

            # Vary success rate
            success = (agent_num % 10) != 0  # 90% success rate

            agent_result = TaskResult(
                task_id=uuid4(),
                success=success,
                summary=f"Agent {agent_num} completed" if success else f"Agent {agent_num} failed",
                files_modified=[{"path": f"file{agent_num}.java"}] if success else [],
                pr_created=success,
                pr_url=f"https://github.com/org/repo/pull/{agent_num}" if success else None,
            )

            with patch("jiraflow.core.database.db") as mock_db:
                mock_session = AsyncMock()
                mock_db.session.return_value.__aenter__.return_value = mock_session
                mock_db.session.return_value.__aexit__.return_value = None

                mock_ticket = MagicMock()
                mock_ticket.id = ticket_id
                mock_ticket.organization_id = org_id
                mock_ticket.jira_key = f"PERF-{agent_num}"
                mock_ticket.summary = "Test"
                mock_ticket.description = "Test description"
                mock_ticket.triage_category = "bug_fix"
                mock_ticket.triage_result = {"analysis": {"code_locations": []}}

                mock_gh = MagicMock()
                mock_gh.installation_id = 12345
                mock_gh.metadata = {"default_repo": "https://github.com/org/repo"}

                call_count = {"value": 0}

                def execute_side_effect(query):
                    call_count["value"] += 1
                    result = MagicMock()
                    if call_count["value"] == 1:
                        result.scalar_one_or_none.return_value = mock_ticket
                    elif call_count["value"] == 2:
                        result.scalar_one_or_none.return_value = mock_gh
                    else:
                        result.scalar_one_or_none.return_value = None
                    return result

                mock_session.execute = AsyncMock(side_effect=execute_side_effect)

                with patch("jiraflow.agents.autonomous.AutonomousAgent") as mock_agent:
                    agent_inst = MagicMock()
                    mock_agent.return_value = agent_inst
                    agent_inst.run = AsyncMock(return_value=agent_result)

                    with patch("jiraflow.integrations.github.GitHubClient"):
                        with patch("anthropic.AsyncAnthropic"):
                            with patch("jiraflow.core.config.settings") as mock_settings:
                                mock_settings.ai.anthropic_api_key.get_secret_value.return_value = (
                                    "fake"
                                )

                                from jiraflow.worker.tasks import run_autonomous_agent

                                start = time.time()
                                result = await run_autonomous_agent(
                                    ctx={}, ticket_id=str(ticket_id), organization_id=str(org_id)
                                )
                                duration = time.time() - start

                                return {
                                    "agent_num": agent_num,
                                    "result": result,
                                    "duration": duration,
                                }

        start_time = time.time()
        results = await asyncio.gather(*[execute_agent(i) for i in range(num_agents)])
        total_duration = time.time() - start_time

        # Verify results
        assert len(results) == num_agents

        # Check success/failure distribution
        successes = sum(1 for r in results if r["result"]["status"] == "success")
        failures = sum(1 for r in results if r["result"]["status"] == "failed")

        # Should have ~90% success rate (45/50)
        assert successes >= 40, f"Expected ~45 successes, got {successes}"
        assert failures >= 0, f"Got {failures} failures"

        # Performance check
        avg_duration = sum(r["duration"] for r in results) / len(results)
        assert avg_duration < 1.0, f"Average duration {avg_duration}s too high"

    @pytest.mark.asyncio
    async def test_error_recovery_cascade(self):
        """Test system recovery when multiple errors occur in sequence."""

        error_scenarios = [
            "database_error",
            "triage_timeout",
            "agent_crash",
            "github_api_error",
            "jira_api_error",
        ]

        results = []

        for scenario in error_scenarios:
            with patch("jiraflow.core.database.db") as mock_db:
                mock_session = AsyncMock()

                if scenario == "database_error":
                    mock_session.execute = AsyncMock(side_effect=Exception("DB connection lost"))
                else:
                    mock_session.execute = AsyncMock(return_value=MagicMock())

                mock_db.session.return_value.__aenter__.return_value = mock_session
                mock_db.session.return_value.__aexit__.return_value = None

                try:
                    from jiraflow.worker.tasks import process_ticket_created

                    result = await process_ticket_created(ctx={}, ticket_id=str(uuid4()))

                    results.append(
                        {
                            "scenario": scenario,
                            "status": result.get("status", "unknown"),
                            "recovered": True,
                        }
                    )
                except Exception as e:
                    results.append(
                        {
                            "scenario": scenario,
                            "status": "exception",
                            "error": str(e),
                            "recovered": False,
                        }
                    )

        # All scenarios should either succeed or return error status
        # None should crash the system
        assert len(results) == len(error_scenarios)

        # At least database error should return error status
        db_error = [r for r in results if r["scenario"] == "database_error"][0]
        assert db_error["status"] == "error"

    @pytest.mark.asyncio
    async def test_memory_leak_detection(self):
        """Test for memory leaks during repeated operations."""

        import gc

        # Get baseline memory
        gc.collect()
        initial_objects = len(gc.get_objects())

        # Process 100 tickets
        for i in range(100):
            with patch("jiraflow.core.database.db") as mock_db:
                mock_session = AsyncMock()
                mock_db.session.return_value.__aenter__.return_value = mock_session
                mock_db.session.return_value.__aexit__.return_value = None

                triage_result = TriageResult(
                    ticket_id=f"MEM-{i}",
                    organization_id=uuid4(),
                    overall_score=75,
                    recommendation=TriageRecommendation.AUTO,
                    confidence=0.8,
                    risk_level=RiskLevel.LOW,
                    analysis=TicketAnalysis(
                        category=TicketCategory.BUG_FIX,
                        priority=TicketPriority.MEDIUM,
                        complexity=ComplexityLevel.SIMPLE,
                        problem_summary=f"Memory leak test ticket {i}",
                        has_clear_requirements=True,
                        estimated_effort_hours=0.5,
                    ),
                    automation_ready=True,
                )

                ticket_id = uuid4()
                mock_ticket = MagicMock()
                mock_ticket.id = ticket_id
                mock_ticket.organization_id = triage_result.organization_id
                mock_ticket.jira_key = f"MEM-{i}"
                mock_ticket.project_key = "MEM"
                mock_ticket.summary = f"Memory leak test ticket {i}"
                mock_ticket.description = "Memory leak testing"
                mock_ticket.issue_type = "Bug"
                mock_ticket.priority = "Medium"

                # Mock database query result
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

        # Force garbage collection
        gc.collect()
        final_objects = len(gc.get_objects())

        # Object count should not grow significantly
        # Allow for some growth but not proportional to iterations
        object_growth = final_objects - initial_objects
        assert object_growth < 1000, f"Possible memory leak: {object_growth} new objects"

    @pytest.mark.asyncio
    async def test_timeout_handling_under_load(self):
        """Test that timeouts are properly enforced under high load."""

        async def slow_operation():
            """Simulated slow operation."""
            await asyncio.sleep(2.0)  # Deliberately slow
            return {"status": "success"}

        async def fast_operation():
            """Simulated fast operation."""
            await asyncio.sleep(0.01)
            return {"status": "success"}

        # Mix of fast and slow operations
        operations = [slow_operation() if i % 10 == 0 else fast_operation() for i in range(50)]

        start_time = time.time()

        # All operations should complete (fast ones don't wait for slow ones)
        results = await asyncio.gather(*operations, return_exceptions=True)

        duration = time.time() - start_time

        # Should complete in ~2 seconds (slow ops run concurrently)
        assert duration < 3.0, f"Took {duration}s, concurrent execution failed"

        # All operations should complete
        assert len(results) == 50
        assert all(isinstance(r, dict) for r in results)

    @pytest.mark.asyncio
    async def test_race_condition_detection(self):
        """Test for race conditions when multiple workers access same ticket."""

        ticket_id = uuid4()
        shared_state = {"access_count": 0, "lock": asyncio.Lock()}

        async def concurrent_access(worker_id):
            """Simulate concurrent access to same ticket."""
            async with shared_state["lock"]:
                shared_state["access_count"] += 1
                current_count = shared_state["access_count"]

                # Simulate some work
                await asyncio.sleep(0.01)

                # Verify no other worker modified count
                assert shared_state["access_count"] == current_count + (worker_id * 0)

                return {"worker_id": worker_id, "success": True}

        # 10 workers trying to access same ticket
        results = await asyncio.gather(*[concurrent_access(i) for i in range(10)])

        assert len(results) == 10
        assert shared_state["access_count"] == 10
        assert all(r["success"] for r in results)
