# SuperMemory + memU Integration Plan (Competitive/Backup Layer)

## Goal
Use memU as the primary long-term canonical memory, with SuperMemory as a **competitive backup/redundancy layer** for decision retention and cross-plane continuity.

## 1) What agents must write (critical only)

### Always write to both when it is critical:
- **Decision**: architecture choice, policy changes, tradeoff calls, go/no-go, gate bypasses.
- **Artifact**: deliverables, files, commands, scripts, outputs, PR links, test evidence.
- **Failure + Recovery**: blocker + mitigation + final state.

### Recommended write rule
- Every agent writes at most 1–5 **critical memories per task session** unless a task truly generates more.
- Every critical item must include **actionability**: who/what/when/why + evidence location.

## 2) Dual-write workflow

```
Task result is critical
  -> write to daily memory log (append-only)
  -> mirror into MEMORY.md if structural/project-level truth changed
  -> write into memU as primary (`memory_type` + metadata)
  -> write into SuperMemory as backup (same payload/id + extra provenance)
```

### memU-first payload (primary)
Use `memU.add(...)`:
- `memory_type`: one of `decision|fact|lesson|pattern|failure`
- `agent_id`: `lenny|rosie|winnie|macklemore`
- `parent_id`: optional pointer for follow-ups
- `confidence`: 0.0–1.0
- `metadata`: canonical envelope below

### SuperMemory payload (backup)
Use a deterministic envelope matching memU metadata for interoperability:
- same content + same IDs
- add field `canonical_backup=true`
- add `origin_system: "memu"`

## 3) Canonical metadata envelope (shared)
Use these metadata keys on every critical write (memU + SuperMemory):

- `custom_id`: deterministic unique id
  - format: `sm::<region>::<date>::<agent>::<type>::<slug>::<sha8>`
  - example: `sm::ops::2026-02-18::lenny::decision::memu-sync::d12f9c4a`
- `tags`: array of canonical tags
- `title`: short 1-line summary
- `decision_state`: `proposed|approved|deprecated|overridden`
- `created_at`: ISO8601 UTC
- `artifact_paths`: array of file paths changed/read
- `evidence`: array of evidence references (request IDs, test IDs, command + output hashes)
- `source`: `agent-run` or `human`
- `scope`: `lane|cross-lane|system`
- `run_id`: current task/session id
- `dupe_key`: canonical hash for dedupe (see below)
- `links`: optional array (related memories, tickets, PRs)

### Recommended tags
- `lane:<agent>`
- `memory:critical`
- `type:decision|artifact|failure|lesson|pattern`
- `topic:<slug>` e.g. `topic:memu`, `topic:dashboard`
- `state:active|deprecated`
- `urgency:p0|p1|p2|p3`

### Dedupe key
`dupe_key = sha256(normalized(content) + memory_type + agent_id + custom_id)`
- On duplicate writes, set `custom_id` with next sequence suffix or reference prior item in `links`.

## 4) Search strategy (memU + SuperMemory)

Priority order:
1. **memU semantic search** (`/search`) for local speed and fresh access weights.
2. If low-confidence/empty, query SuperMemory by:
   - text + semantic search
   - tags filter (`lane:*`, `topic:*`, `type:*`, `state:active`)
   - `custom_id` prefix or exact
3. Merge results; prefer highest of:
   - memU similarity + recency
   - SuperMemory confidence/retrieval score
4. De-duplicate by `custom_id`/`dupe_key` before returning.

## 5) Sync loop with local MEMORY artifacts

### Daily (nightly cron)
- Ingest `memory/YYYY-MM-DD.md` new entries:
  - extract sections marked `##`, `###`, or explicit keywords (`DECISION`, `FAILURE`, `ACTION`, etc.)
  - promote only critical entries to memU/SuperMemory if not already present (`dupe_key` miss)
- Maintain a local ledger `memory/_memory_sync_state.json` (or similar) with last synced UTC and counts.

### Backfill and reconciliation (weekly)
- Compare last `N` days of
  - DAILY logs
  - `MEMORY.md` major updates
  - memU entries with `scope:*`
  - SuperMemory mirror entries
- Generate a reconciliation report in `memory/RECOVERY_SYNC.md` with:
  - missing-in-either counts
  - duplicate/conflict IDs
  - action suggestions (promote/promoted/retire)

### Conflict resolution
- If local files and memU disagree on a critical decision, keep **local canonical decision** and re-write both stores.
- If memU and SuperMemory disagree (same `custom_id`, different content/confidence), keep higher evidence-graded payload and mark loser as `state:deprecated` with `decision_state="overridden"`.

## 6) Suggested agent runbook (simple)
1. Perform work.
2. Write critical output to local log (`memory/YYYY-MM-DD.md`).
3. Update `MEMORY.md` if process/infrastructure truth changed.
4. Create 1 memU `add(...)` call with standard metadata.
5. Create 1 SuperMemory write with same `custom_id` and evidence.
6. Verify both writes succeeded (or log failure + retry strategy).
7. Tag all outputs with `memory:critical` and `lane:<agent>`.

## 7) Failure handling
- Write failures are not blockers for completing local execution.
- If memU is down: continue normal work, prioritize SuperMemory + local file-first records.
- If SuperMemory is down: continue memU + local only; mark queued backup retries (30m, 4h, daily).
- If both stores down: mark `source=local-only` + explicit evidence in daily log.

---

This gives you a durable primary+backup memory stack: **fast local structure + resilient external safety net** without double-maintenance complexity.