# Memory System (memU + SuperMemory) — Operating Standard

## Goals
- **Fast recall** (low-latency search)
- **Correct recall** (scoped, deduped, auditable)
- **Durable long-term memory** (survives agent resets/compactions)
- **Delegation-aware** (agents can pick up tasks *because* memory is queryable)

## Layers (what lives where)
1) **Ephemeral chat context**: current session context window
2) **Daily logs**: `/home/michael-fethe/.openclaw/workspace/memory/YYYY-MM-DD.md`
3) **Long-term distilled memory**: `/home/michael-fethe/.openclaw/workspace/MEMORY.md`
4) **Shared vector memory (target)**: **memU** (Railway Postgres + pgvector)
5) **Competitive/backup KB**: **SuperMemory** (external)

## Canonical write rule
- If it matters in 7+ days: write it to **memU** (and/or SuperMemory) + ensure it is reflected in **MEMORY.md**.
- If it matters in 24–72h only: daily log is sufficient.

## Memory object conventions (proposed)
When writing to memU/SuperMemory, every item should include:
- `type`: `decision | fact | plan | artifact | status | task | contact | credential_ref`
- `scope`: `org | project | repo | system | agent | user`
- `tags`: hierarchical tags (`project:jiraflow`, `infra:openclaw`, `lane:lenny`)
- `source`: `chat | file | github | cron | manual`
- `time`: ISO-8601
- `payload_hash`: stable hash of normalized content (dedupe + idempotency)
- `links`: pointers to files/PRs/issues

## Retrieval (proposed)
Default retrieval should be **hybrid**:
- strict metadata filters first (scope/project/agent)
- keyword match + vector similarity
- recency boost (but never override scope filters)

## Non-consensus (but high-leverage) ideas
- **Event-sourced memory**: store raw events append-only; derive summaries/facts asynchronously.
- **Write-ahead log for delegation**: every spawned task writes a `task_started` + `task_done` memory record with a stable task id.
- **Memory assertions**: allow agents to store `assertion` items that can be contradicted later (track confidence + provenance).

## QA: proof-first gate
A handoff is only valid if it includes:
- store status code + request id
- search status code + request id
- payload hash (to prove what was written)

## Smoke test
Use:
- `scripts/memu_smoketest.sh` with env vars `MEMU_API_KEY` and (optional) `MEMU_BASE_URL`

Example:
```bash
export MEMU_API_KEY="..."
./scripts/memu_smoketest.sh
```

## Current known issues (as of 2026-02-18)
- `GET /api/v1/memu/health` works, but `POST /api/v1/memu/store` returns **404** — backend route mismatch/deployment drift.
- Brave Search subscription token invalid (research constrained).
