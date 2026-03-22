import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from jiraflow.api.middleware.rate_limit import RateLimitMiddleware


class _ExplodingLimiter:
    async def check_limit(self, *args, **kwargs):  # pragma: no cover
        raise AssertionError("Rate limiter should not be called for excluded paths")


@pytest.mark.parametrize(
    "path",
    [
        "/health",
        "/ready",
        "/status",
        "/api/v1/health",
        "/api/v1/ready",
        "/api/v1/status",
    ],
)
def test_rate_limit_middleware_excludes_health_endpoints(path: str):
    app = FastAPI()

    # Add a route for each tested path
    @app.get(path)
    def _ok():
        return {"ok": True}

    app.add_middleware(RateLimitMiddleware, limiter=_ExplodingLimiter())

    client = TestClient(app)
    resp = client.get(path)
    assert resp.status_code == 200
    assert resp.json() == {"ok": True}
