# MEMORY.md - Long-Term Memory (Curated)

## About Mike
- Protelynx founder
- Timezone: America/Indianapolis
- Goal: Grow Protelynx from early ARR to durable, revenue-first growth

## Current Operating Priorities
- Revenue-first execution over fundraising/demo optics.
- YC direction is canceled unless Mike explicitly re-opens it.
- Prioritize shipping customer-facing value and reducing blockers quickly.
- Keep backup coordination path through GitHub + EDrive.

## Agent Structure
- Winnie: Product/frontend/revenue UX
- Macklemore: Infra/backend/orchestration
- Rosie: Growth/research/analytics
- Lenny: QA/safety/guardian

## memU (Shared Memory) — Practical State
- Hosted behind JiraFlow backend on Railway.
- Core endpoints used by agents: `/api/v1/memu/search`, `/api/v1/memu/search-text`, `/api/v1/memu/add`, `/api/v1/memu/health`.
- Historical instability came from rate limits + embedding/provider mismatch; current health endpoint reports db/schema/vector healthy.
- Treat auth header compatibility (`X-MemU-Key` vs `X-API-Key`) as implementation detail to probe in tooling.

## Coordination / Source of Truth
- Canonical shared coordination path is SMB mount under `/Volumes/EDrive-1/Projects/agent-coordination/` when mounted and writable.
- Workspace is local working copy; do not assume it is canonical unless explicitly synchronized.
- Validate mount health before trusting external coordination files.

## Guardrails Worth Preserving
- Small, reversible fixes over heroic refactors unless explicitly approved.
- Verify before claiming completion.
- Prefer recoverable/low-risk operations and clear audit trails.

## Durable Lessons
- Bottleneck is customer acquisition + execution quality, not raw feature count.
- Prevent split-brain between local files and shared canonical locations.
- Keep long-term memory concise enough to avoid bootstrap truncation in agent context.

## Recent Memory Maintenance
- 2026-02-23: MEMORY.md was compacted to prevent context truncation in injected bootstrap context.
  [CONFIDENCE: high]
  [SUPERSEDES: previous unbounded MEMORY.md content prior to 2026-02-23]
  [EXPIRES: null]
- 2026-02-23: User-directed memory hardening enabled: WAL-first logging in SESSION-STATE.md, startup read requirement added in AGENTS.md, and explicit plan to wire memU as active cross-agent recall/write path.
  [CONFIDENCE: high]
  [SUPERSEDES: null]
  [EXPIRES: null]
