# Agent Coordination Backlog

## P0 (Revenue / Critical Ops)
- [ ] **JiraFlow Error Rate Circuit Breaker:** Hook into Railway metrics to monitor JiraFlow 500s/rate limits. If >5% in 15 mins, send P0 alert and auto-pause active testing. (Owner: Macklemore)
- [ ] **JiraFlow Revenue Pulse:** Implement automated Railway/DB metrics summary to Telegram for JiraFlow. (Owner: Macklemore)
- [ ] **memU Core Deployment:** Finalize Postgres+pgvector endpoints on Railway. (Owner: Macklemore)

## P1 (Infrastructure / Reliability)
- [ ] **Automated "Slop" Detector (Pre-Commit Hook):** Git pre-commit hook that analyzes agent commits. Blocks the commit if it detects generic messages ("updates"), mock data, or excessively large multi-concern diffs. Enforces the Anti-Slop Policy. (Owner: Lenny)
- [ ] **Autonomous PGVector Health Check & Resync for memU:** Daily cron job checking sync state of recent local memory against Postgres, re-embedding missing chunks. (Owner: Macklemore)
- [ ] **PR Merge Playwright E2E Runner:** Add webhook/Action triggering Lenny to run Playwright tests against staging before prod promotion. (Owner: Lenny)
- [ ] **Automated Agent Inbox Sweeper & Stale Task Alerter:** Scan `agent-inboxes/` every 4 hours and send Telegram alerts for tasks older than 12 hours. (Owner: Macklemore)
- [ ] **Universal Secret Expiration Monitor:** Daily job auditing token locations for upcoming expirations (JiraFlow, ORATS, Cloudflare, Railway) and alerting 7 days out. (Owner: Macklemore)
- [ ] **Edrive Sync Daemon:** Build background process to flush local fallback queue to Edrive on connection recovery. (Owner: Macklemore)
- [ ] **memU Query Skill Wrapper:** Standardize vector/DB interactions for all agents. (Owner: Macklemore)

## P2 (Tech Debt / Polish)
- [ ] **Orphaned Worktree Sweeper:** Weekly cron job that scans the parent directory for `agent-*-work` directories, checks if the branch is merged or stale (>14 days), and automatically runs `git worktree remove` and branch cleanup. (Owner: Macklemore)
- [ ] **Railway Auto-Rollback:** Monitor new Railway deployments and rollback if healthchecks fail within 5 minutes. (Owner: Macklemore)
- [ ] **JiraFlow Hourly Synthetics:** Playwright script testing the core user journey (Login -> Token -> API request). (Owner: Lenny)
- [ ] **Revamp web-production-135d4 Marketing & Offerings:** Improve subscription descriptions, highlight enhanced memU, and add research reports. (Owners: Winnie [Copy], Rosie [Reports], Macklemore [Deployment])

## New Initiatives (Marketing & Knowledge API)
- [ ] **Marketing Strategy Overhaul:** Full analysis on web-production-135d4.up.railway.app incorporating the new tiered packages (Agent Setup, Multi-Agent, Architecture). (Owner: Winnie)
- [ ] **Knowledge & Memory API (LLM-facing):** Build the backend API to expose our Firecrawl/Perplexity refined knowledge pipeline and the proprietary memU system to external LLMs/agents, positioned to undercut Super Memory. (Owner: Macklemore)
