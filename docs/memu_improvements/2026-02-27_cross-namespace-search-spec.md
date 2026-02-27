# memU Spec: Cross-Namespace Search (2026-02-27 15:00 ET)

## Signal
MemOS 2.x and Letta's ArchivalMemory both expose unified search across memory partitions.
Current memU requires callers to know the namespace upfront — cross-cutting queries are impossible.

## Gap
- Agent querying "what do we know about JiraFlow?" must hit 4+ namespaces separately.
- No fan-out or merge layer exists.

## Proposed Change
Add `GET /memories/search?q=...&namespaces=*` (or comma-list):
- Fan-out search to requested namespaces in parallel.
- Merge + re-rank results by score descending.
- Return unified list with `namespace` field on each result.
- Default: caller's own namespace only (backward-compatible).

## Priority: Medium
Unlocks multi-agent coordination use cases with minimal DB schema change.
