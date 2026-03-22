from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from jiraflow.api.middleware.errors import setup_error_handlers


def test_http_exception_status_is_preserved_with_standard_error_shape() -> None:
    app = FastAPI()
    setup_error_handlers(app)

    @app.get("/boom")
    async def boom():
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Please try again later.")

    client = TestClient(app)
    response = client.get("/boom")

    assert response.status_code == 429
    body = response.json()
    assert body["error"]["code"] == "rate_limit_exceeded"
    assert "Rate limit" in body["error"]["message"]
