"""Tests for health check endpoints."""

from fastapi.testclient import TestClient


class TestHealthEndpoints:
    """Tests for health check endpoints."""

    def test_health_check_returns_ok(self, client: TestClient):
        """Health check should return healthy status."""
        response = client.get("/health")

        assert response.status_code == 200
        assert response.headers.get("cache-control") == "no-store, max-age=0"
        data = response.json()
        assert data["status"] == "healthy"

    def test_health_check_includes_version(self, client: TestClient):
        """Health check should include version + build info."""
        response = client.get("/health")

        data = response.json()
        assert "version" in data
        assert "build_sha" in data

    def test_readiness_check(self, client: TestClient):
        """Readiness check should verify dependencies."""
        response = client.get("/ready")

        assert response.headers.get("cache-control") == "no-store, max-age=0"
        assert response.status_code in [200, 503]
        data = response.json()
        # Endpoint returns "status" field with "ready" or "not_ready"
        assert "status" in data
        assert "checks" in data

    def test_liveness_check(self, client: TestClient):
        """Liveness check (health endpoint) should always succeed when app is running."""
        response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"

    def test_status_endpoint_requires_auth(self, client: TestClient):
        """Detailed status should not be publicly accessible (leaks dependency info)."""
        response = client.get("/status")
        assert response.status_code in (401, 403)

    def test_version_endpoint(self, client: TestClient):
        """Version endpoint should return app version + build info."""
        response = client.get("/version")

        assert response.headers.get("cache-control") == "no-store, max-age=0"
        assert response.status_code == 200
        data = response.json()
        assert "version" in data
        assert "build_sha" in data
        assert "name" in data
        assert "environment" in data

    def test_startup_check(self, client: TestClient):
        """Startup check should return startup status."""
        response = client.get("/startup")

        assert response.headers.get("cache-control") == "no-store, max-age=0"
        assert response.status_code in [200, 503]
        data = response.json()
        assert "status" in data
        assert "ready" in data

    def test_api_v1_health_alias(self, client: TestClient):
        """/api/v1 exposes health routes; status is protected, others are public."""
        for path in ("/api/v1/health", "/api/v1/ready", "/api/v1/version"):
            resp = client.get(path)
            assert resp.status_code in (200, 503)
            assert resp.headers.get("content-type", "").startswith("application/json")

        status_resp = client.get("/api/v1/status")
        assert status_resp.status_code in (401, 403)
        assert status_resp.headers.get("content-type", "").startswith("application/json")


class TestWorkerHeartbeatEndpoint:
    async def test_worker_health_is_degraded_when_missing(self, async_client, monkeypatch):
        """Worker health should return 503 when heartbeat is missing.

        We mock `check_worker` to avoid requiring a real Redis instance in tests.
        """

        from jiraflow.core.health import HealthCheckResult, HealthStatus

        async def fake_check_worker() -> HealthCheckResult:
            return HealthCheckResult(
                name="worker",
                status=HealthStatus.DEGRADED,
                message="No worker heartbeat detected",
                details={"redis_keys_tried": ["jiraflow:worker:health"]},
            )

        monkeypatch.setattr("jiraflow.core.health.check_worker", fake_check_worker)

        resp = await async_client.get("/api/v1/health/worker")
        assert resp.headers.get("cache-control") == "no-store, max-age=0"
        assert resp.status_code == 503
        data = resp.json()
        assert data["status"] in ("degraded", "unhealthy")
        assert "heartbeat" in data["message"].lower()

    async def test_worker_health_is_healthy_when_present(self, async_client, monkeypatch):
        """Worker health should return 200 when a fresh heartbeat is present.

        Mocked to avoid depending on Redis TTL semantics.
        """

        from jiraflow.core.health import HealthCheckResult, HealthStatus

        async def fake_check_worker() -> HealthCheckResult:
            return HealthCheckResult(
                name="worker",
                status=HealthStatus.HEALTHY,
                message="Worker heartbeat present",
                details={"redis_key": "jiraflow:worker:health"},
            )

        monkeypatch.setattr("jiraflow.core.health.check_worker", fake_check_worker)

        resp = await async_client.get("/api/v1/health/worker")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "healthy"
        assert data["details"]["redis_key"] == "jiraflow:worker:health"


class TestCircuitBreakerAdminEndpoints:
    async def test_admin_metrics_require_auth(self, async_client):
        """Admin-style metrics endpoints should not be publicly accessible."""
        for path in ("/circuits", "/metrics", "/degradation", "/status"):
            resp = await async_client.get(path)
            assert resp.status_code in (401, 403)

    async def test_status_allows_admin_role(self, async_client, db_session, db_user, mock_organization):
        """Admin role should be able to view detailed health (200/503 depending on deps)."""
        from jiraflow.auth.jwt import create_access_token
        from jiraflow.core.models import OrganizationMembershipModel, OrganizationModel

        org = OrganizationModel(id=mock_organization.id, name=mock_organization.name, slug="test-org")
        db_session.add(org)

        membership = OrganizationMembershipModel(
            user_id=db_user.id,
            organization_id=org.id,
            role="admin",
            is_active=True,
        )
        db_session.add(membership)
        await db_session.commit()

        token = create_access_token(user_id=db_user.id, org_id=org.id)
        headers = {"Authorization": f"Bearer {token}"}

        resp = await async_client.get("/status", headers=headers)
        assert resp.status_code in (200, 503)
        data = resp.json()
        assert "status" in data
        assert "version" in data
        assert "checks" in data

    async def test_reset_circuit_breaker_requires_auth(self, async_client):
        response = await async_client.post("/circuits/nonexistent/reset")
        assert response.status_code in (401, 403)

    async def test_reset_circuit_breaker_requires_settings_update_permission(
        self,
        async_client,
        db_session,
        db_user,
        mock_organization,
    ):
        """Reset endpoint should be protected; admin token with org context is required."""
        from jiraflow.auth.jwt import create_access_token
        from jiraflow.core.models import OrganizationMembershipModel, OrganizationModel

        # Ensure org exists
        org = OrganizationModel(id=mock_organization.id, name=mock_organization.name, slug="test-org")
        db_session.add(org)

        # Give user a MEMBER role (should NOT include SETTINGS_UPDATE)
        membership = OrganizationMembershipModel(
            user_id=db_user.id,
            organization_id=org.id,
            role="member",
            is_active=True,
        )
        db_session.add(membership)
        await db_session.commit()

        token = create_access_token(user_id=db_user.id, org_id=org.id)
        headers = {"Authorization": f"Bearer {token}"}

        response = await async_client.post("/circuits/nonexistent/reset", headers=headers)
        assert response.status_code == 403

    async def test_reset_circuit_breaker_allows_admin_role(
        self,
        async_client,
        db_session,
        db_user,
        mock_organization,
    ):
        """Admin role should be able to hit the reset endpoint (404 if circuit doesn't exist)."""
        from jiraflow.auth.jwt import create_access_token
        from jiraflow.core.models import OrganizationMembershipModel, OrganizationModel

        org = OrganizationModel(id=mock_organization.id, name=mock_organization.name, slug="test-org")
        db_session.add(org)

        membership = OrganizationMembershipModel(
            user_id=db_user.id,
            organization_id=org.id,
            role="admin",
            is_active=True,
        )
        db_session.add(membership)
        await db_session.commit()

        token = create_access_token(user_id=db_user.id, org_id=org.id)
        headers = {"Authorization": f"Bearer {token}"}

        response = await async_client.post("/circuits/nonexistent/reset", headers=headers)
        assert response.status_code == 404
