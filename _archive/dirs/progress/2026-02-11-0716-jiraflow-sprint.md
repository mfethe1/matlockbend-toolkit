# 15-Minute Sprint — JiraFlow

## Task Chosen
Hardened billing usage-limit dependency to prevent runtime crashes when organization plans are represented as plain strings instead of enums.

## Why This Matters
`CheckLimit` runs on ticket triage endpoints. If `organization.plan` arrives as a string (e.g., from ORM deserialization), prior code attempted `.value` and could throw an `AttributeError`, causing a 500 and blocking core paid flows.

## What Shipped
- Updated `src/jiraflow/billing/limits.py`:
  - Accepts both enum plans and raw string plans.
  - Uses safe extraction: `getattr(plan, "value", plan)`.
  - Gracefully falls back to `PlanType.FREE` on malformed values without crashing.

- Added test coverage in `tests/billing/test_limits_dependency.py`:
  1. Accepts string plan values and maps correctly to `PlanType.STARTER`.
  2. Falls back to FREE for invalid plan values.
  3. Preserves 402 response contract when limits are exceeded.

## Validation
Ran:
- `.venv/bin/pytest -q tests/billing/test_limits_dependency.py tests/billing/test_plan_overrides.py`

Result:
- **6 passed**

## Commit
- Commit created in `jira_agent_local` with sprint changes.
