# JiraFlow 15-min sprint (2026-02-12 18:45 ET)

## Goal
Add observability for **grace-period (past_due)** access when using `require_plan()` so we don’t silently allow paid-tier endpoints while billing is delinquent.

## Change shipped
- **Behavior:** When `require_plan()` sees `subscription_status` not active but `is_grace_period=True`, it now logs:
  - event: `subscription_in_grace_period`
  - fields: `organization_id`, `status`
- **Test:** Added unit test ensuring grace-period is allowed and warning is emitted.

## Files changed
- `src/jiraflow/billing/gating.py`
- `tests/billing/test_gating.py`

## Test run
```bash
cd jira_agent_local
uv run pytest -q tests/billing/test_gating.py::TestRequirePlan::test_allows_grace_period_for_paid_plan_and_logs_warning
```

## Commit
- `d67bb84` — Log grace-period access in require_plan
