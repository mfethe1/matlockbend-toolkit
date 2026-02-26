# 15-Min Sprint — OptionsFlow (Trading)

**Time:** 2026-02-11 19:01 America/Indianapolis  
**Project:** OptionsFlow (`trading/`)

## Task Chosen
Harden earnings-event risk filter to avoid opening short-premium positions exactly at the configured minimum earnings buffer day.

## Why This Matters
Selling premium right on the earnings buffer boundary still carries elevated gap risk. Tightening this check reduces avoidable blowups and improves capital preservation.

## Changes Shipped
1. **Earnings window logic tightened** in `trading/main.py`
   - Changed filter from:
     - reject when `days_until_earnings < min_days_before_earnings`
   - To:
     - reject when `days_until_earnings <= min_days_before_earnings`
   - Message now clearly states strict requirement: `> min_days_before_earnings`.

2. **New regression test added** in `trading/tests/test_main_proposals.py`
   - `test_scan_for_opportunities_rejects_earnings_on_minimum_buffer_day`
   - Verifies an earnings event exactly 7 days away is rejected when buffer is 7.

## Validation
Ran:
```bash
trading/.venv/bin/python -m pytest trading/tests/test_main_proposals.py -q
```

Result: **26 passed**

## Commit
Planned commit message:
`trading: make earnings buffer strict and add boundary test`
