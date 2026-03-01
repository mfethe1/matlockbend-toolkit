# BuildBid: Change-Order Diff Engine + Trade Schedule Graph

**Date:** 2026-03-01  
**Commit:** 2bd996e  
**Commit Message:** feat: change-order diff engine + trade schedule/dependency graph (H24 + H10-S2)

## Test Results
- **Total Tests Passing:** 338 (was 290 baseline — +48 new tests)
- **Failures:** 0
- **Skipped:** 31 (pre-existing skips for live integration tests)
- **Test Files:** 28 passed | 3 skipped

## Files Created

### Libraries
- `src/lib/change-order-diff.ts` — Change-Order Diff Engine (H24)
  - `diffEstimates(baseEstimate, revisedEstimate): EstimateDiff`
  - Detects added, removed, modified line items
  - Computes totalDelta + percentChange
- `src/lib/trade-schedule-graph.ts` — Trade Schedule/Dependency Graph (H10-S2)
  - `buildTradeScheduleGraph(trades): TradeNode[]`
  - `validateTradeDependencies(packages): ValidationResult`
  - `computeCriticalPath(graph): string[]`
  - Encodes full CSI MasterFormat division dependencies

### API Route
- `src/app/api/estimate/diff/route.ts` — POST endpoint, auth required

### Tests
- `tests/change-order-diff.test.ts` — 8 tests (all passing)
- `tests/trade-schedule-graph.test.ts` — 6 tests (all passing)

## Key Dependency Rules Encoded
- Site work (01) → Concrete (03) → Masonry (04)
- Structural (05) → Thermal/Moisture (07)
- MEP rough-in (15/16/23) → Drywall/Finishes (09)
- Topological sort + critical path marking via DFS

## Build Status
✅ Production build passed (`next build`) — `/api/estimate/diff` route deployed.
