# 15-Minute Sprint Report — JiraFlow

- **Time:** 2026-02-11 20:01 (America/Indianapolis)
- **Project:** JiraFlow (`jira_agent_local`)
- **Sprint Goal:** Improve upgrade conversion messaging with concrete savings data

## What I shipped

Implemented a billing recommendation enhancement so upgrade prompts now include estimated monthly savings from annual billing (when available).

### Code changes
1. **`src/jiraflow/billing/recommendations.py`**
   - Added `estimated_monthly_savings` calculation in `analyze_upgrade_need`.
   - Added helper `_estimate_monthly_savings_from_annual(plan_type)`.
   - Updated `_generate_upgrade_message(...)` to append annual-savings hint for upgrade recommendations.
   - Wired calculated value into `UpgradeRecommendation.estimated_monthly_savings`.

2. **`tests/billing/test_recommendations.py`**
   - Added `FakeUsageTracker` test helper.
   - Added `test_upgrade_includes_annual_savings_hint` to validate:
     - upgrade is recommended under high usage,
     - recommended plan is selected,
     - `estimated_monthly_savings > 0`,
     - upsell copy includes annual savings hint.

## Validation

Ran:

```bash
./.venv/bin/pytest -q tests/billing/test_recommendations.py
```

Result: **13 passed**.

## Commit

- **Repo:** `jira_agent_local`
- **Commit:** `166e351`
- **Message:** `billing: add annual savings hints to upgrade recommendations`

## Impact

- Stronger value framing in upgrade prompts (clear dollar-savings signal).
- Better monetization UX for revenue plan upgrades (Starter/Pro/Team annual conversion).
