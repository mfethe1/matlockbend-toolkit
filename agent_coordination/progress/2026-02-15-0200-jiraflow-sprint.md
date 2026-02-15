# JiraFlow Sprint — 2026-02-15 02:00 (15 min)

## Goal
Quick reliability/docs win: make FastAPI docstrings for core health endpoints actually register as docstrings (previously they were placed after a header assignment, so Python treated them as a no-op string literal).

## Change
- `src/jiraflow/api/routes/health.py`
  - Moved the docstrings for `/health` and `/ready` to be the first statement in the function.
  - Kept `Cache-Control: no-store, max-age=0` behavior unchanged.

## Why it matters
- Improves generated OpenAPI/Swagger docs (and any introspection) for health endpoints.
- Helps operators/monitors understand semantics of probes without reading code.

## Tests
- `uv run pytest -q tests/core/test_health_worker.py::test_check_worker_fresh_heartbeat_is_healthy`

## Commit
- `2118926` — Fix FastAPI health endpoint docstrings
