# Spec: Periodic Memory Compaction for memU
Date: 2026-02-28

## Problem
memU accumulates many fine-grained notes per namespace over time. Retrieval quality degrades as older, redundant entries crowd semantic search results. No cleanup path exists.

## Proposed Fix
Weekly compaction job per namespace:
1. Fetch all entries older than 30 days in namespace
2. Group by semantic similarity (cosine > 0.92)
3. Summarize each cluster into one canonical entry (LLM call)
4. Delete originals, write merged entry with `compacted_from: [ids]`

## Why Now
- docs/memu_improvements has 20+ specs; memory-research namespace likely has similar drift
- Reduces token cost on retrieval and keeps top-k results high-signal

## Action Items
- [ ] Write compaction script: `scripts/memu_compact.py --namespace memory-research --days 30`
- [ ] Schedule weekly cron (Sunday 2 AM)
- [ ] Add `compacted_from` field to memU schema
- [ ] Verify retrieval quality before/after with 5 test queries

## Impact
- Cleaner, lower-redundancy memory namespace
- Faster semantic search (fewer low-quality candidates)
- ~30% token reduction on long-running research namespaces
