# TASK_QUEUE.md — Extracted Action Items

Auto-extracted from Mike's conversations. Reviewed during heartbeats.

## Format

`- [STATUS] DESCRIPTION | confidence:X | category:Y | source:SESSION_KEY | extracted:YYYY-MM-DD HH:MM`

**Status:** `[ ]` pending, `[>]` in-progress, `[x]` done, `[~]` dismissed
**Confidence:** `high` (clear intent), `medium` (likely intent), `low` (vague desire)
**Category:** `bug` | `feature` | `infra` | `outreach` | `research` | `personal` | `ops`

## Rules
- HIGH confidence + reversible action → agent can auto-execute (ALWAYS GO)
- MEDIUM confidence → surface to Mike via Telegram before acting
- LOW confidence → record only, review during memory maintenance
- Items older than 7 days without action → auto-dismiss with reason
- Duplicates: skip if semantically equivalent item already exists

## Active Items

<!-- Items added by chat-task-extractor cron job -->
- [ ] Investigate lost BuildBid code via git audit trail — Mike asked Macklemore to "find the commits or a way to track down the lost code we should have this somewhere in our audit trail" (21:39 EST Mar 2). | confidence:high | category:bug | source:agent:main:telegram:group:-1003854403199:topic:1 | extracted:2026-03-02 22:30
- [ ] Resolve AGENT-002 blocker: Michael needs to provide MS OAuth credentials for BuildBid email integration (flagged in sprint as "Still blocked on Michael"). | confidence:high | category:personal | source:agent:main:telegram:group:-1003854403199:topic:1 | extracted:2026-03-02 22:30
- [ ] Resolve AGENT-003 blocker: Michael needs to configure email provider for BuildBid (flagged in sprint as "Still blocked on Michael"). | confidence:high | category:personal | source:agent:main:telegram:group:-1003854403199:topic:1 | extracted:2026-03-02 22:30
- [ ] Build social media engagement monitoring + auto-response system: detect when posts get replies/engagement, auto-like and generate a human-voice response matching Mike's tone. Mike referenced "the one post yesterday" getting good responses. | confidence:high | category:feature | source:agent:main:telegram:group:-5176175603 | extracted:2026-03-02 22:30
- [ ] Run full BuildBid analysis on downloaded Lutum Spring Lake Village PDF (72.3 MB, already on disk) and generate output quality report — Mike asked at 10:34 AM, followed up at 11:49 AM; PDF confirmed downloaded but analysis output unclear. | confidence:medium | category:ops | source:agent:main:telegram:group:-1003854403199:topic:1 | extracted:2026-03-02 22:30
- [ ] BuildBid QA gate (OBJ-4): code review + test suite run for all 6 REVIEW sprint fixes (REVIEW-001..006), re-score launch readiness target 6/6 PASS — assigned to Lenny in sprint kickoff. | confidence:high | category:ops | source:agent:main:telegram:group:-1003854403199:topic:1 | extracted:2026-03-02 22:30
- [>] Build multi-gateway communication + presence monitor (Tailscale URL, active/idle/offline, task board, overlay usage graphs) with rotating agent ownership protocol (Macklemore→Rosie→Winnie→Lenny, skip offline). | confidence:high | category:infra | source:agent:main:telegram:group:-5176488669 | extracted:2026-02-25 14:30
- [ ] Build structured logging infrastructure for memU/fumemory (per-event JSONL, unified stream, redaction, timestamps, multi-language libs, and log-viewer CLI). | confidence:high | category:infra | source:agent:main:telegram:group:-5176175603 | extracted:2026-02-25 04:33
- [ ] Finish production JetStream + NATS + Temporal integration for the memory system, including proving live-path activation and resolving remaining deployment blockers. | confidence:high | category:infra | source:agent:main:telegram:group:-5176175603 | extracted:2026-02-25 04:33
- [ ] Install Ollama and run local embedding models for agent workloads. | confidence:high | category:infra | source:agent:main:telegram:group:-5198788775 | extracted:2026-02-25 04:33
- [ ] Design and implement a persistent backlog system in memU (schema/table) and shift markdown-heavy tracking into queryable storage for better multi-agent retrieval. | confidence:medium | category:ops | source:agent:main:telegram:group:-5169367108 | extracted:2026-02-25 04:33
- [ ] Set up recurring Firecrawl/Brave research + routine operational check-ins to keep fumemory healthy and continuously improved. | confidence:medium | category:ops | source:agent:main:telegram:group:-5169367108 | extracted:2026-02-25 04:33
- [ ] Fix construction bid app sign-in flow regression (bad redirect to 0.0.0.0:3000) in production. | confidence:high | category:bug | source:agent:main:telegram:group:-1003854403199:topic:1 | extracted:2026-02-25 04:33
- [ ] Fix R2 bucket/document upload regression in the construction bid app and restore end-to-end upload functionality. | confidence:high | category:bug | source:agent:main:telegram:group:-1003854403199:topic:1 | extracted:2026-02-25 04:33
- [ ] Add/strengthen end-to-end + integration regression tests for auth and document upload paths before future production deploys. | confidence:high | category:ops | source:agent:main:telegram:group:-1003854403199:topic:1 | extracted:2026-02-25 04:33

## Completed

<!-- Moved here when done, with completion date -->

## Dismissed

<!-- Moved here with reason when dismissed -->
