# memU tiny spec: memory patch-log (2026-02-19 03:12 ET)

Research signal: Letta Context Repositories uses git-style versioning for agent memory.

## Change
- Add optional `metadata.parent_version` and `metadata.change_note` on PUT /memories.
- On update, append immutable row in `memu_memory_versions`:
  - `(memory_id, version, content, metadata, created_at)`
- Add `GET /memories/history?agent_id=&namespace=&key=`.

## Goal
Enable traceable memory edits, conflict review, and safe rollback without changing current read API.
