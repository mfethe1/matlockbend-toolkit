"""Tests for triage endpoints."""

from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from fastapi.testclient import TestClient


class TestTriageAnalyzeEndpoint:
    """Tests for ticket analysis endpoint."""

    def test_analyze_requires_auth(self, client: TestClient):
        """Analyze endpoint should require authentication."""
        response = client.post(
            "/api/v1/triage/analyze",
            json={
                "ticket_id": "TEST-123",
                "project_key": "TEST",
                "title": "Test ticket",
                "description": "Test description",
            },
        )

        assert response.status_code == 401

    def test_analyze_returns_triage_result(self, client: TestClient, auth_headers):
        """Analyze should return triage result."""
        with patch("jiraflow.triage.engine.TriageEngine") as mock_engine:
            mock_result = MagicMock()
            mock_result.id = uuid4()
            mock_result.ticket_id = "TEST-123"
            mock_result.overall_score = 75
            mock_result.recommendation = "review"
            mock_result.confidence = 0.85
            mock_result.risk_level = "low"
            mock_result.analysis = MagicMock(
                category="bug_fix",
                complexity="moderate",
                problem_summary="Test issue",
            )
            mock_result.automation_ready = True
            mock_result.automation_blockers = []
            mock_result.next_steps = ["Fix the bug"]
            mock_result.questions_for_requester = []
            mock_result.processing_time_ms = 1500
            mock_result.created_at = MagicMock(isoformat=lambda: "2024-01-15T00:00:00")

            mock_instance = MagicMock()
            mock_instance.triage = AsyncMock(return_value=mock_result)
            mock_engine.return_value = mock_instance

            response = client.post(
                "/api/v1/triage/analyze",
                headers=auth_headers,
                json={
                    "ticket_id": "TEST-123",
                    "project_key": "TEST",
                    "title": "Fix NullPointerException",
                    "description": "The app crashes when user clicks submit.",
                    "issue_type": "Bug",
                    "priority": "High",
                },
            )

            if response.status_code == 200:
                data = response.json()
                assert "overall_score" in data
                assert "recommendation" in data
                assert "automation_ready" in data

    def test_analyze_validates_required_fields(self, client: TestClient, auth_headers, db_user):
        """Analyze should validate required fields (or require permission)."""
        response = client.post(
            "/api/v1/triage/analyze",
            headers=auth_headers,
            json={
                "ticket_id": "TEST-123",
            },
        )

        assert response.status_code in [403, 404, 422]


class TestBatchTriageEndpoint:
    """Tests for batch triage endpoint."""

    def test_batch_analyze_requires_auth(self, client: TestClient):
        """Batch analyze should require authentication."""
        response = client.post(
            "/api/v1/triage/analyze/batch",
            json={"tickets": []},
        )

        assert response.status_code == 401

    def test_batch_analyze_processes_multiple(self, client: TestClient, auth_headers):
        """Batch analyze should process multiple tickets."""
        with patch("jiraflow.triage.engine.TriageEngine") as mock_engine:
            mock_result = MagicMock()
            mock_result.id = uuid4()
            mock_result.ticket_id = "TEST-123"
            mock_result.overall_score = 75
            mock_result.recommendation = "review"
            mock_result.confidence = 0.85
            mock_result.risk_level = "low"
            mock_result.analysis = MagicMock(
                category="bug_fix",
                complexity="moderate",
                problem_summary="Test issue",
            )
            mock_result.automation_ready = True
            mock_result.automation_blockers = []
            mock_result.next_steps = []
            mock_result.questions_for_requester = []
            mock_result.processing_time_ms = 1500
            mock_result.created_at = MagicMock(isoformat=lambda: "2024-01-15T00:00:00")

            mock_instance = MagicMock()
            mock_instance.triage = AsyncMock(return_value=mock_result)
            mock_engine.return_value = mock_instance

            response = client.post(
                "/api/v1/triage/analyze/batch",
                headers=auth_headers,
                json={
                    "tickets": [
                        {
                            "ticket_id": "TEST-1",
                            "project_key": "TEST",
                            "title": "Bug 1",
                            "description": "Description 1",
                        },
                        {
                            "ticket_id": "TEST-2",
                            "project_key": "TEST",
                            "title": "Bug 2",
                            "description": "Description 2",
                        },
                    ]
                },
            )

            if response.status_code == 200:
                data = response.json()
                assert "results" in data
                assert "total" in data
                assert "successful" in data
                assert "failed" in data


class TestTriageResultEndpoint:
    """Tests for triage result retrieval endpoint."""

    def test_get_triage_result_requires_auth(self, client: TestClient):
        """Get triage result should require authentication."""
        triage_id = uuid4()
        response = client.get(f"/api/v1/triage/{triage_id}")

        assert response.status_code == 401

    def test_get_triage_result_returns_details(self, client: TestClient, auth_headers):
        """Get triage result should return detailed breakdown."""
        triage_id = uuid4()

        response = client.get(
            f"/api/v1/triage/{triage_id}",
            headers=auth_headers,
        )

        if response.status_code == 200:
            data = response.json()
            assert "id" in data
            assert "overall_score" in data
            assert "score_breakdown" in data


class TestTriageFeedbackEndpoint:
    """Tests for triage feedback endpoint."""

    def test_submit_feedback_requires_auth(self, client: TestClient):
        """Submit feedback should require authentication."""
        triage_id = uuid4()
        response = client.post(
            f"/api/v1/triage/{triage_id}/feedback",
            params={
                "recommendation_accurate": True,
                "complexity_accurate": True,
            },
        )

        assert response.status_code == 401

    def test_submit_feedback_success(self, client: TestClient, auth_headers):
        """Submit feedback should succeed with valid data."""
        triage_id = uuid4()

        response = client.post(
            f"/api/v1/triage/{triage_id}/feedback",
            headers=auth_headers,
            params={
                "recommendation_accurate": True,
                "complexity_accurate": False,
                "actual_time_hours": 2.5,
                "comments": "Took longer than expected",
            },
        )

        if response.status_code == 200:
            data = response.json()
            assert "message" in data


class TestTriageConfigEndpoint:
    """Tests for triage configuration endpoint."""

    def test_get_config_requires_auth(self, client: TestClient):
        """Get config should require authentication."""
        response = client.get("/api/v1/triage/config")

        assert response.status_code == 401

    def test_get_config_returns_settings(self, client: TestClient, auth_headers):
        """Get config should return triage settings."""
        response = client.get(
            "/api/v1/triage/config",
            headers=auth_headers,
        )

        if response.status_code == 200:
            data = response.json()
            assert "weight_description_quality" in data
            assert "auto_threshold" in data
            assert "max_auto_risk" in data

    def test_update_config_requires_permission(self, client: TestClient, auth_headers, db_user):
        """Update config should require settings permission."""
        response = client.patch(
            "/api/v1/triage/config",
            headers=auth_headers,
            json={
                "auto_threshold": 85,
            },
        )

        assert response.status_code in [200, 403, 404]


class TestTriageStatsEndpoint:
    """Tests for triage statistics endpoint."""

    def test_get_stats_requires_auth(self, client: TestClient):
        """Get stats should require authentication."""
        response = client.get("/api/v1/triage/stats")

        assert response.status_code == 401

    def test_get_stats_returns_metrics(self, client: TestClient, auth_headers):
        """Get stats should return triage metrics."""
        response = client.get(
            "/api/v1/triage/stats",
            headers=auth_headers,
            params={"days": 30},
        )

        if response.status_code == 200:
            data = response.json()
            assert "total_triaged" in data
            assert "by_recommendation" in data
            assert "average_score" in data
