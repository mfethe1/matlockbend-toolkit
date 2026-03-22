# Synthetic Customer Panel

Use a rotating panel of 15 synthetic customer perspectives to judge whether autoresearch findings are improving customer satisfaction and utility value, not just feature count.

## Rotation policy
- Keep 15 perspectives active at a time.
- Refresh the panel every 21 days.
- Preserve a core of 5 stable roles for longitudinal comparison.
- Rotate 10 roles/variants to avoid overfitting to stale personas.

## Core metrics (0-10 unless noted)
- `task_success_rate`
- `time_to_value`
- `perceived_clarity`
- `trust_confidence`
- `utility_value`
- `willingness_to_adopt`
- `willingness_to_pay`
- `friction_count` (count, later normalized to 0-10)
- `objection_severity`
- `customer_satisfaction_score`

## Optimization targets
1. Customer satisfaction score
2. Utility value
3. Time to value
4. Trust/confidence
5. Willingness to adopt

## Decision rules
- Default panel mode is `hard-to-please`: assume users are impatient, skeptical, price-sensitive, and willing to abandon weak flows quickly.
- Inject friction deliberately during evaluation: ambiguous copy, interrupted flow, budget pushback, trust concerns, missing integrations, and mobile constraints.
- Ship candidate backlog items only when at least 4 high-weight personas improve with no severe regression in trust or clarity.
- Block changes when skeptical-buyer, compliance-risk, or controller-finance scores fall by more than 0.8 points.
- Promote items only when weighted utility value improves by >=1.5, time to value improves by >=1.0, and trust/confidence does not decline.
- Reject items that only impress power users while hurting first-time users, finance, or skeptical buyers.

## Ledger additions
For each run, append:
- `panel_id`
- `rotation_epoch`
- `weighted_scores`
- `top_objections`
- `recommended_backlog_items`
- `retest_after`
