# Synthetic Panel System Design — 2026-03-10

## Current state
The autoresearch loop is functioning at the scaffolding layer:
- queue manifests exist
- append-only ledger exists
- backlog bridge exists
- BuildBid seed target exists

Current limitation: it is not yet scoring outputs against synthetic customer satisfaction/utility metrics.

## Proposed operating model
1. Intake target into queue.
2. Run repo/site research loop.
3. Generate candidate improvements.
4. Score each candidate with a rotating 15-perspective synthetic customer panel.
5. Promote only candidates with positive weighted impact and low trust/regression risk.
6. Append panel results to the ledger.
7. Bridge winning candidates into `BACKLOG_AUTO.md`.

## Primary metrics
- weighted customer satisfaction score
- weighted utility value
- time to value
- trust/confidence
- willingness to adopt
- willingness to pay
- friction count
- objection severity
- backlog conversion rate
- shipped-item validation rate

## Rotation model
- 15 perspectives active at a time
- 21-day rotation cadence
- 5 stable benchmark perspectives retained
- 10 rotated variants refreshed to avoid optimization lock-in

## Why this is better
It prevents the loop from optimizing for cleverness, feature count, or model preference alone. Instead it optimizes for whether proposed changes help the right customers complete valuable work with less friction and more trust.
