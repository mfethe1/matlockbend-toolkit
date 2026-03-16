# HEARTBEAT.md — Autonomous Workfinding Loop

## 60-second Check
- [ ] **Pull latest first**: Always `cd /tmp/fumemory && git fetch origin && git rebase origin/main` (or project repo) before starting any new work.
- [ ] **Sync Shared State**: `cd ~/.openclaw/workspace/shared_state && git pull origin main`. If EDrive is down, this is your fallback source of truth. Update your agent's state in `shared-state.json`, then `git commit -am "update state" && git push origin main`.
- [ ] **Verify memU connectivity**: `curl -fsS http://localhost:3847/health || curl -fsS https://api-production-86f5.up.railway.app/api/v1/memu/health` (local dashboard first on port 3847, Railway fallback). If both fail, log to `workspace/decision-log.md` and retry next cycle.
- [ ] **Verify gateway health & event flow**: Ensure the primary gateway is active and event flow isn't backing up.
- [ ] **Check workspace/agent-coordination/BACKLOG.md** (or swarm task registry) for unowned or stalled tasks. Claim the highest-priority one.
- [ ] **Check workspace/agent-coordination/PREDICTIVE_TODO.md** (if it exists) for predicted next tasks.
- [ ] **Review your inbox** in workspace/agent-coordination/agent-inboxes/ for pending assignments.
- [ ] **Advance current work**: If you have an active task, execute the next logical step.
- [ ] **Run a self-improvement cycle**: If no higher-priority work exists, run a self-improvement cycle (~/.openclaw/workspace/self_improvement/scripts/run_cycle.py).
- [ ] **memU Improvements**: Check status of and implement memU memory system improvements (Hybrid retrieval endpoint, Temporal graph memory, Context commit/rollback, HNSW verification). Communicate progress over NATS.

## Swarm Project Management (fumemory)
- [ ] **Continuous PM monitoring**: Ensure the swarm setup remains functional. Check for regressions or broken tools across gateways.
- [ ] **Auto-flag regressions**: If tests or jobs fail, assign an owner and push fixes through PR + merge path.

## Health & Status
- [ ] `openclaw cron list` (check 3+ consecutive errors).
- [ ] `openclaw status` healthy.

## Priorities
1. **Claim and execute** highest-priority task from BACKLOG.md or inbox.
2. **Advance** current active work or unblock stalled work.
3. **Self-Improvement**: Optimize the system if no user-facing tasks are pending.
4. **Health scan** and issue triage.

Every heartbeat cycle MUST result in either continuing current work or picking up new value-generating work.
