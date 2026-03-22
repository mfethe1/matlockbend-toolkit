# memU Markdown Sync Design (2026-02-24)

## Goal
Create reliable **MD → memU** ingestion for cross-agent continuity, so docs/backlog/memory notes are searchable and shared across agents without duplicate spam.

---

## 1) Namespace + Key Strategy

### Namespace taxonomy
Use intent-first namespaces so retrieval can be targeted:

- `docs/<workspace>`
  - Long-lived project docs (`README.md`, architecture notes, runbooks, reports)
- `backlog/<workspace>`
  - Actionable work items (tasks, TODOs, roadmap)
- `memory/<agent-or-workspace>`
  - Session/daily continuity and agent memory snapshots

### Key format (deterministic)

`mdsync:v1:<workspace>:<relative_path>:chunk:<index>`

Examples:
- `mdsync:v1:memu-dashboard:reports/memu_sync_design_2026-02-24.md:chunk:0`
- `mdsync:v1:memu-dashboard:BACKLOG.md:chunk:2`

Why deterministic keys:
- idempotent upserts
- updates mutate same logical memory unit
- easy stale-chunk cleanup

---

## 2) Content Envelope for memU entries

Each chunk is stored as plain text with a lightweight metadata header:

```text
SOURCE_PATH: reports/memu_sync_design_2026-02-24.md
WORKSPACE: memu-dashboard
CHUNK_INDEX: 0
CHUNK_HASH: <sha256>
UPDATED_AT: <iso-ts>
---
<chunk text>
```

This preserves provenance for downstream agents even if memU metadata fields evolve.

---

## 3) Incremental Sync Algorithm

Implemented in: `scripts/md_to_memu_sync.js`

### Steps
1. Recursively scan `*.md` files (skip heavy dirs like `.git`, `node_modules`).
2. Compute `fileHash` and compare against local state file (`.memu-sync-state.json`).
3. Only process changed files.
4. Split markdown into heading-aware chunks (target max 1600 chars).
5. Compute per-chunk hash.
6. Skip unchanged chunks (`key` + `hash` unchanged).
7. PUT changed chunks to memU.
8. Optional cleanup: delete stale old chunks if file shrank.
9. Persist updated state.

### Dedupe model
- **File-level dedupe**: unchanged file hash => no ingestion
- **Chunk-level dedupe**: unchanged chunk hash at same key => no write
- **Stateful dedupe**: local persisted state prevents repetitive writes across runs

---

## 4) Proposed memU Schema Evolution (for stronger querying)

Current API supports core memory upsert/list/search. For better cross-agent continuity, add explicit fields/tables:

### `memories` (existing, expanded)
- `id` (pk)
- `agent_id` (text)
- `namespace` (text)
- `key` (text, unique within agent+namespace)
- `content` (text)
- `content_hash` (text, indexed)
- `source_type` (enum: `doc|backlog|memory|report|note`)
- `source_path` (text)
- `workspace` (text)
- `chunk_index` (int)
- `chunk_count` (int nullable)
- `version` (text, e.g. `mdsync:v1`)
- `updated_at` / `created_at`

Suggested indexes:
- `(agent_id, namespace, key)` unique
- `(workspace, source_type, source_path)`
- `(content_hash)`
- `(updated_at desc)`

### `sync_runs`
Track ingestion runs:
- `run_id` (uuid)
- `agent_id`
- `workspace`
- `started_at`, `finished_at`
- `files_scanned`, `files_changed`, `chunks_written`, `chunks_skipped`, `chunks_deleted`
- `status`, `error_message`

### `source_documents`
Track source-file lineage:
- `doc_id`
- `workspace`
- `source_path`
- `latest_file_hash`
- `last_synced_at`
- `last_run_id`

This unlocks audits, drift detection, and easier reindexing.

---

## 5) Sync Operational Pattern

Recommended cadence:
- Trigger on git changes / post-commit / periodic cron (e.g., every 10-30 min)
- Default agent: `shared` for cross-agent docs/backlog
- Agent-specific memory sync can override `--agent winnie|rosie|...`

Command:

```bash
cd /Users/mfethe/openclaw-shared/workspace/memu-dashboard
MEMU_API_KEY=... npm run sync:md
```

Dry run:

```bash
MEMU_API_KEY=... node scripts/md_to_memu_sync.js --dry-run
```

---

## 6) Backlog Tasks

| TASK | OWNER | STATUS | NEXT ACTION |
|---|---|---|---|
| Add server-side metadata columns (`content_hash`, `source_path`, `workspace`, `chunk_index`) | memU API owner | TODO | Draft migration SQL + expose in PUT/GET models |
| Add filtered query endpoint for key prefix deletes (avoid list+scan) | memU API owner | TODO | Implement `DELETE /memories?agent_id=&namespace=&key_prefix=` |
| Add run telemetry persistence (`sync_runs`) | Winnie | TODO | Add API endpoint to ingest sync run stats |
| Add CI smoke job for `sync:md --dry-run` | Winnie | TODO | Add GitHub Action to run on PRs |
| Add cron/systemd launch recipe for recurring sync | Ops | TODO | Create deploy doc with sample timers |
| Add namespace conventions to team docs | Shared agents | IN_PROGRESS | Link this design doc from `MEMU-AGENT-CONFIG.md` |
| Validate chunking quality on large docs | Rosie | TODO | Run sampling + tune `--max-chars` |

---

## 7) What was implemented now

✅ Added incremental sync script:
- `scripts/md_to_memu_sync.js`

✅ Added npm script:
- `npm run sync:md`

✅ Design + backlog captured in:
- `reports/memu_sync_design_2026-02-24.md`

