# JiraFlow 15-min Sprint — 2026-02-13 12:30 (America/Indianapolis)

## Goal
Fix API consistency: expose health endpoints under `/api/v1/*` for clients expecting all API routes to live under the versioned prefix.

## Change
- Added a second router include so health routes are available at both:
  - `/health`, `/ready`, `/version`, `/status`, ... (root; k8s probes)
  - `/api/v1/health`, `/api/v1/ready`, `/api/v1/version`, `/api/v1/status`, ... (versioned alias)

Files:
- `src/jiraflow/api/app.py`

## Tests
- `uv run pytest -q tests/api/test_health.py::TestHealthEndpoints::test_api_v1_health_alias`

## Commit
- `2abf550` — "Expose health endpoints under /api/v1"
