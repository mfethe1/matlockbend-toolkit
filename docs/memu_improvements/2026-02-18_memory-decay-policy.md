# memU Improvement — Confidence-Aware Memory Decay & Archival (2026-02-18 15:10 ET)

## Why this improvement
Current memU behaves like an append/update KV memory store. It has no lifecycle policy, so stale/low-confidence memories can accumulate and pollute retrieval over time.

Recent research and frameworks (MemOS feedback/correction patterns, Memoria KG + weighted memory ideas, agent-memory survey work) all converge on one point: **memory quality control matters as much as memory quantity**.

## Current-state gap (vs modern systems)
- ✅ Persistent storage exists.
- ✅ Namespacing and key-based upsert exist.
- ❌ No first-class confidence weighting.
- ❌ No TTL/expiry semantics.
- ❌ No archival tier for old low-value memories.
- ❌ No automatic stale-memory review queue.

## Proposed feature (concrete)
Add a **decay engine** that marks memories for archive using confidence + age + access signals.

### Metadata extensions (non-breaking)
Store/accept these optional fields in `metadata`:
- `confidence`: `high | medium | low`
- `expires_at`: ISO timestamp or null
- `last_accessed_at`: ISO timestamp (set by retrieval path)
- `access_count`: integer
- `source`: string (`user_directive`, `derived_summary`, `system_inferred`, etc.)

### New endpoint
`POST /api/v1/memu/decay/run`

Inputs:
```json
{
  "dry_run": true,
  "age_days": 30,
  "low_confidence_only": true,
  "max_candidates": 200
}
```

Output:
```json
{
  "candidates": [
    {
      "id": 123,
      "agent_id": "shared",
      "namespace": "knowledge",
      "key": "...",
      "reason": ["low_confidence", "expired", "no_access_30d"],
      "score": 0.87
    }
  ],
  "count": 14
}
```

`dry_run=false` moves items to archive tier (soft delete).

### Archive model
- New table: `memu_memories_archive` (same schema + `archived_at`, `archive_reason`).
- Active table keeps only retrieval-eligible memories.
- Restore endpoint: `POST /api/v1/memu/archive/restore` by id.

## Decay score (v1 heuristic)
`score = w1*age_norm + w2*low_confidence + w3*expired + w4*low_access`

Default trigger: archive if `score >= 0.75` and not explicitly pinned (`metadata.pinned=true`).

## Rollout plan
1. Add metadata fields + backward-compatible parser.
2. Track `last_accessed_at/access_count` in read path.
3. Ship dry-run endpoint and weekly cron report.
4. Enable archival for low-confidence + expired only.
5. Expand to low-access aged memories after validation.

## Success metrics
- 20–40% reduction in low-value retrieval hits.
- Lower contradiction/staleness incidents in agent responses.
- Stable or improved recall precision on manual eval set.
