# JiraFlow 15-min Sprint — 2026-02-13 05:00 (America/Indianapolis)

## Goal
Unblock running JiraFlow tests locally by ensuring `uv sync --group dev` installs pytest tooling (pytest-asyncio, pytest-cov, etc.).

## Changes
- Updated `jira_agent_local/pyproject.toml` to include common test/quality tools in `[dependency-groups].dev`.
- Regenerated `uv.lock` via `uv sync --group dev`.

## Verification
- `uv sync --group dev` now installs `pytest-asyncio` (and related tooling).
- `uv run pytest -q` successfully starts and runs tests (previously failed at import time due to missing `pytest_asyncio`).
  - Note: suite currently reports failures in `tests/api/test_workflows.py` (pre-existing), but the harness now executes.

## Commit
- `dev: include pytest tooling in uv dev group`
