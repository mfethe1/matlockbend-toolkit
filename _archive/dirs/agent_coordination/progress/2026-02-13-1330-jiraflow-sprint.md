# JiraFlow 15-minute sprint — 2026-02-13 13:30 ET

## Goal
Unbreak No-Code Workflows API router so it can be included in a FastAPI app and matches the test suite’s expected routes.

## What I shipped
- Fixed `src/jiraflow/api/routes/workflows.py` router configuration:
  - Added `prefix="/workflows"` so routes mount under `/workflows`.
  - Replaced invalid empty-string paths (`""`) with root paths (`"/"`) for list/create.

This resolves the FastAPI include_router setup error and prevents 404s when hitting `/workflows`.

## Tests
- `uv run pytest -q tests/api/test_workflows.py::TestWorkflowCRUD::test_list_workflows_empty`

## Commit
- `de96f8b` — Fix workflows router prefix and root paths
