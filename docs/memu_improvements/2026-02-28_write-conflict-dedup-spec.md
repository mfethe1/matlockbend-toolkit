# Spec: Write-Conflict Deduplication for Concurrent Agent Upserts
Date: 2026-02-28

## Problem
When multiple agents (Macklemore, Lenny, Rosie, Winnie) upsert memories with similar content
near-simultaneously (e.g., during pulse cycles), the corpus accumulates near-duplicate entries.
These degrade search precision and inflate token budgets.

## Proposal
1. On upsert, compute cosine similarity of incoming embedding vs. top-3 existing entries in same namespace.
2. If similarity >= 0.95 AND same `source_agent` → merge (update existing, discard incoming).
3. If similarity >= 0.95 AND different `source_agent` → keep both but tag with `conflict=true` for audit.
4. Expose `/api/v1/memu/dedup-report` endpoint returning counts of near-duplicate clusters per namespace.
5. Weekly cron: auto-collapse clusters where all members have `conflict=false`.

## Impact
- Reduces corpus bloat from multi-agent pulse writes
- Improves vector search recall quality
- No data loss (merge is additive: latest content wins, timestamps preserved)

## Priority: Medium
