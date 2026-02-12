# JiraFlow — 15-min sprint (2026-02-12 15:45 ET)

## Goal
Add a lightweight CI signal so PRs fail fast on lint/typecheck/unit tests.

## Shipped
- Added GitHub Actions workflow `.github/workflows/test.yml`:
  - Triggers on PRs + pushes to `main`
  - Uses `astral-sh/setup-uv` + `uv sync --group dev`
  - Runs `make ci` (ruff + mypy + pytest unit suite)

## Commit
- `ci: add GitHub Actions workflow for lint/typecheck/tests` (38a6771)

## Notes
This repo previously had a GitHub Actions workflow for *integration* (calling the JiraFlow API), but no workflow to validate the server/SDK code itself.
