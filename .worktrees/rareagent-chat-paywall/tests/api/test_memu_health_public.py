from fastapi import FastAPI
from fastapi.testclient import TestClient

from jiraflow.api.routes import memu as memu_module


class _ScalarResult:
    def __init__(self, value):
        self._value = value

    def first(self):
        return self._value


class _ExecResult:
    def __init__(self, value):
        self._value = value

    def scalars(self):
        return _ScalarResult(self._value)


class _FakeSession:
    async def execute(self, _query):
        # 1) vector extension exists, 2) memory_vectors table exists, 3) row count
        if not hasattr(self, "_step"):
            self._step = 0
        self._step += 1
        if self._step == 1:
            return _ExecResult("vector")
        if self._step == 2:
            return _ExecResult("memory_vectors")
        return _ExecResult(7)


async def _fake_get_memu_session():
    yield _FakeSession()


def test_memu_health_is_public_and_returns_status_without_auth():
    app = FastAPI()
    app.include_router(memu_module.router, prefix="/api/v1")
    app.dependency_overrides[memu_module.get_memu_session] = _fake_get_memu_session

    client = TestClient(app)
    response = client.get("/api/v1/memu/health")

    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert body["schema"] == "ok"
    assert body["vector"] == "ok"
    assert body["total_memories"] == 7
