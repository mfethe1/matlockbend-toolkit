# Agent Coordination Backlog

## P0 (Revenue / Critical Ops)
- [ ] **JiraFlow Error Rate Circuit Breaker:** Hook into Railway metrics to monitor JiraFlow 500s/rate limits. If >5% in 15 mins, send P0 alert and auto-pause active testing. (Owner: Macklemore)
- [ ] **JiraFlow Revenue Pulse:** Implement automated Railway/DB metrics summary to Telegram for JiraFlow. (Owner: Macklemore)
- [ ] **memU Core Deployment:** Finalize Postgres+pgvector endpoints on Railway. (Owner: Macklemore) — 2026-03-10 Lenny update: branch `lenny/filtered-retrieval-upgrade` pushed with metadata-filter-first hybrid retrieval, keyword prefilter, vector rerank, recency boost, and optional SuperMemory fallback hook; targeted retrieval tests pass.

## P1 (Infrastructure / Reliability)
- [ ] **Automated Task Complexity Router (L1-L5 Enforcer):** Pre-flight hook/interceptor for subagent creation that estimates task complexity and rejects unnecessary multi-agent workflow escalations. (Owner: Macklemore)
- [ ] **Self-Healing Workflow Monitor:** Heartbeat monitor for all cron jobs. If a job misses its window or fails 3 times consecutively, disable it and create a proactive-inbox finding. (Owner: Macklemore)
- [ ] **Automated "Slop" Detector (Pre-Commit Hook):** Git pre-commit hook that analyzes agent commits. Blocks the commit if it detects generic messages ("updates"), mock data, or excessively large multi-concern diffs. Enforces the Anti-Slop Policy. (Owner: Lenny)
- [ ] **Autonomous PGVector Health Check & Resync for memU:** Daily cron job checking sync state of recent local memory against Postgres, re-embedding missing chunks. (Owner: Macklemore)
- [ ] **PR Merge Playwright E2E Runner:** Add webhook/Action triggering Lenny to run Playwright tests against staging before prod promotion. (Owner: Lenny)
- [ ] **Automated Agent Inbox Sweeper & Stale Task Alerter:** Scan `agent-inboxes/` every 4 hours and send Telegram alerts for tasks older than 12 hours. (Owner: Macklemore)
- [ ] **Universal Secret Expiration Monitor:** Daily job auditing token locations for upcoming expirations (JiraFlow, ORATS, Cloudflare, Railway) and alerting 7 days out. (Owner: Macklemore)
- [ ] **Edrive Sync Daemon:** Build background process to flush local fallback queue to Edrive on connection recovery. (Owner: Macklemore)
- [ ] **memU Query Skill Wrapper:** Standardize vector/DB interactions for all agents. (Owner: Macklemore)

- [ ] **Automated Agent Cost/Token Budget Enforcer:** Daemon to actively monitor and kill subagents that exceed strict timeout/token budgets (120s/180s/600s/1200s). (Owner: Macklemore)
- [ ] **Automated "Mulch" (Expertise) Pruner:** Weekly cron job to scan and archive stale tactical (>14d) and observational (>30d) memory entries. (Owner: Macklemore)
## P2 (Tech Debt / Polish)
- [ ] **Orphaned Worktree Sweeper:** Weekly cron job that scans the parent directory for `agent-*-work` directories, checks if the branch is merged or stale (>14 days), and automatically runs `git worktree remove` and branch cleanup. (Owner: Macklemore)
- [ ] **Railway Auto-Rollback:** Monitor new Railway deployments and rollback if healthchecks fail within 5 minutes. (Owner: Macklemore)
- [ ] **JiraFlow Hourly Synthetics:** Playwright script testing the core user journey (Login -> Token -> API request). (Owner: Lenny)
- [ ] **Revamp web-production-135d4 Marketing & Offerings:** Improve subscription descriptions, highlight enhanced memU, and add research reports. (Owners: Winnie [Copy], Rosie [Reports], Macklemore [Deployment])

## New Initiatives (Marketing & Knowledge API)
- [ ] **Marketing Strategy Overhaul:** Full analysis on web-production-135d4.up.railway.app incorporating the new tiered packages (Agent Setup, Multi-Agent, Architecture). (Owner: Winnie)
- [ ] **Knowledge & Memory API (LLM-facing):** Build the backend API to expose our Firecrawl/Perplexity refined knowledge pipeline and the proprietary memU system to external LLMs/agents, positioned to undercut Super Memory. (Owner: Macklemore)

## New Ideas (Daily Innovation Scout - 2026-03-08)
- [ ] **Automated Peer Review Dispatcher (Cross-Agent PRs):** Cron job to enforce the "PR Review by Second Agent" mandate. Scans for new branches authored by an agent and drops an assignment payload into the assigned QA agent's inbox (e.g., Lenny reviews Macklemore). (Owner: Macklemore)
- [ ] **Agent Worktree Dependency Cacher (pnpm/hardlink interceptor):** Automate dependency caching for `git worktree add ../agent-<name>-work` so agents don't waste time and tokens reinstalling packages in isolated directories. (Owner: Macklemore)
## New Ideas (Daily Innovation Scout - 2026-03-09)
- [ ] **JiraFlow API Revenue Path Synthetic Monitor:** High-frequency script (every 15m) to validate JiraFlow API contract and billing flow exactly, preventing silent revenue regressions. (Owner: Macklemore)
- [ ] **Agent State Dead-Letter Queue (Stall Recovery):** Automated watcher for stale `status/` files and `agent-inboxes/` (>12h). Alerts Telegram and attempts heartbeat restart to prevent silent agent death. (Owner: Macklemore)
