# OptionsFlow 15-Minute Sprint — 2026-02-11 17:16 EST

## Objective
Improve trade quality guardrails by blocking low-premium entries that do not meet configured return thresholds.

## Shipped Improvement
- Added minimum **credit-to-risk ratio enforcement** in `RiskManager.add_position`.
- New logic rejects positions where `premium_collected / risk_amount < config.min_credit_to_risk_ratio`.
- This aligns execution with config policy and prevents weak setups from entering the book.

## Files Changed
- `trading/risk_manager.py`
- `trading/tests/test_risk_manager_state.py`

## Tests
- Ran: `pytest -q` (in `trading/`)
- Result: **60 passed**

## Git
- Commit: `d4f9c9c`
- Message: `trading: enforce minimum credit-to-risk ratio on new positions`

## Impact
- Directly improves expected premium quality per unit risk.
- Reduces acceptance of low-edge trades before broker integration.
