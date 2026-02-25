# memU Improvement Spec: Research Namespace Minimum Schema (2026-02-24)

## Problem
Current memU adoption is inconsistent: many writes in `/recent` lack `metadata.agent` and `metadata.namespace`, making ownership/audit difficult.

## Proposal
Require this minimum metadata for research notes:
- `namespace`: `memory-research`
- `agent`: `macklemore|winnie|rosie|lenny|main`
- `source`: tool/script/path
- `confidence`: `high|medium|low`
- `expires`: ISO8601 or null
- `supersedes`: id/date or null

## Acceptance Gate (tiny)
Add a pre-write validator in write scripts/cron jobs:
- If `namespace == memory-research` and required keys missing, fail fast.

## Expected Impact
- Better adoption telemetry by agent/namespace
- Cleaner retrieval filters for memory R&D notes
- Lower stale-memory risk via explicit confidence/expiry
