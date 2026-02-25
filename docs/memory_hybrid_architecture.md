# Hybrid Memory Architecture: File Memory + memU Shared State

## Objective
Keep the normal file-based memory system as the durable source of truth while memU provides cross-gateway retrieval and distribution.

## Layered Design
1. **Local durable memory (authoritative on each gateway)**
   - `memory/YYYY-MM-DD.md` (append-only raw daily notes)
   - `MEMORY.md` (curated synthesis)
   - `memory/heartbeat-state.json` (periodic check state)

2. **memU replication layer (shared retrieval/state bus)**
   - File writes enqueue replication events to `artifacts/memory_fabric/memu_sync_queue.jsonl`
   - A separate memU sync worker consumes queue events and writes to memU
   - memU remains query-first for cross-gateway context and workflow coordination

3. **Cross-gateway workflow state**
   - Store task/workflow records in memU with stable IDs
   - Include owner gateway, lease timestamp, status, and heartbeat
   - Use lease expiry to recover abandoned tasks after node/gateway failure

## Conflict and Consistency Rules
- File system is authoritative for personal/DM notes on each gateway.
- memU is authoritative for shared workflow state.
- For mirrored memory records, latest write wins with explicit timestamps + writer gateway ID.
- Never delete daily notes; synthesis is append-only snapshots.

## Privacy Controls
- Daily notes and MEMORY.md only loaded in private contexts.
- Group contexts should only use directional summaries.
- Sync worker should tag memory records with sensitivity level and enforce channel guards.

## Robustness Upgrades (recommended)
1. Queue durability: rotate + checksum `memu_sync_queue.jsonl`.
2. Idempotency keys: hash(path + timestamp + content) to avoid duplicate memU writes.
3. Replay mode: recover unsynced events after outages.
4. Lease-based task claiming for distributed workflows.
5. Health watchdog: alert if sync lag exceeds threshold (e.g., >15 minutes).
6. Weekly synthesis quality check: stale/contradictory pattern detection.
