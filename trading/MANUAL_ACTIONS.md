# Manual Actions Required

## 🚨 Zombie Position Removal (Priority: Low)
**Date Identified:** 2026-02-14
**Issue:** Account contains 3,840 shares of CUSIP `91337M104` (Equity).
**Status:** API considers it "Unresolvable" (400 Bad Request on Order).
**Value:** $0.00 (Worthless/Expired).
**Action Required:**
1. Log in to Schwab Web Interface.
2. Attempt to "Close Position" manually.
3. If that fails, contact Schwab Support to remove "Worthless Security" from account.
4. **Do not attempt to fix via API anymore.**

## 🔍 Context
- **Symbol:** `91337M104`
- **Quantity:** 3,840
- **Account:** ...267CE8
- **Error:** `Could not resolve instrument [asset type: EQUITY, symbol: 91337M104]`
