"""Tests for request id middleware.

This middleware is critical for correlating logs/traces across proxies and services.
"""


def test_request_id_generated_when_missing(client):
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200

    request_id = resp.headers.get("X-Request-ID")
    assert request_id is not None
    assert isinstance(request_id, str)
    # UUID4 string length is 36 (including dashes). We don't validate exact format,
    # just that it's non-empty and reasonably sized.
    assert 1 <= len(request_id) <= 128


def test_request_id_preserved_when_provided(client):
    resp = client.get("/api/v1/health", headers={"X-Request-ID": "abc-123"})
    assert resp.status_code == 200
    assert resp.headers.get("X-Request-ID") == "abc-123"


def test_request_id_regenerated_when_too_long(client):
    long_id = "x" * 1000
    resp = client.get("/api/v1/health", headers={"X-Request-ID": long_id})
    assert resp.status_code == 200

    request_id = resp.headers.get("X-Request-ID")
    assert request_id is not None
    assert request_id != long_id
    assert 1 <= len(request_id) <= 128
