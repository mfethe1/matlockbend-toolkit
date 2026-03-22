# 15-Minute Sprint — OptionsFlow (Trading Platform)

## Objective
Reduce bad fills and malformed quote risk in position sizing.

## Shipped
- Added resilient stock-price extraction in `trading/main.py` via `_extract_stock_price_from_quote()` with support for:
  - `day.c`
  - `min.c`
  - `lastTrade.p`
  - `prevDay.c`
- Added dynamic liquidity contract caps based on underlying price via `_contract_liquidity_cap()`:
  - `>= $500` → max 5 contracts
  - `>= $250` → max 7 contracts
  - `< $250` → max 10 contracts
- Updated `calculate_position_sizing()` to fail closed when no valid positive price is found (returns zero sizing).

## Tests Added
- `test_calculate_position_sizing_rejects_quote_without_price_fields`
- `test_calculate_position_sizing_uses_last_trade_price_fallback`

## Validation
- `pytest -q trading/tests`
- Result: **73 passed**

## Commit
- `962a5a5` — trading: harden sizing with quote fallback and liquidity caps
