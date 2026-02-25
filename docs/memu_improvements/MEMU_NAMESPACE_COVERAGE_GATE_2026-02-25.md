# MEMU_NAMESPACE_COVERAGE_GATE_2026-02-25

## Problem
Recent memU sample (n=100) shows namespace coverage at 16% (84 records missing `metadata.namespace`), hurting routing/search quality.

## Proposal (focused)
Add a lightweight write-side gate in `tools/memu_client.sh`:
1. If namespace missing/blank, auto-set `namespace="unclassified"`.
2. Add metadata flag `namespace_inferred=true` when fallback is applied.
3. Emit one-line stderr warning with agent/key for observability.

## Acceptance Criteria
- New writes via `memu_client.sh add/store` always include `metadata.namespace`.
- Search filters by namespace no longer miss client-written rows.
- Adoption audit target: namespace coverage in recent feed rises from 16% to >=60% in 7 days.
