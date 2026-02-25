# memU tiny spec: fast-add recaller queue (2026-02-18 19:05 ET)

Inspired by MemOS v2.0.4 "recaller for fast-add".

## Change
Add optional deferred enrichment on write:
- `PUT /memories` accepts `metadata.fast_add=true`
- Store memory immediately (low latency)
- Enqueue background job to compute tags/links/near-duplicates
- Persist enrichment into metadata (`tags`, `related_ids`, `dup_score`)

## Goal
Reduce write latency while improving retrieval quality after async enrichment.
