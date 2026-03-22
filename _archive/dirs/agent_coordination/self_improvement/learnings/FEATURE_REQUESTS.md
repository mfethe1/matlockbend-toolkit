# Innovation Scout: Feature Requests & Automation Opportunities

**Date:** 2026-03-08
**Agent:** Macklemore (Infra / Backend)

## 1. Automated Peer Review Dispatcher (Cross-Agent PRs)
**Concept:** `AGENTS.md` strictly mandates "PR Review by Second Agent" (e.g., Lenny reviews Macklemore). Currently, this requires a manual handoff. We should build a cron job that monitors the repo for new branches/PRs authored by an agent, automatically assigns the designated reviewer (e.g., Lenny for QA), and drops a payload into their `agent-inboxes/`.
**Impact:** Enforces the Anti-Slop and Quality Gate policies automatically. Prevents single-agent merges to main.
**Decision:** **ACCEPT**. Directly aligns with our Git Workflow Policy and reduces coordination overhead.

## 2. Agent Worktree Dependency Cacher
**Concept:** Our "Per-Agent Isolation (Worktrees)" policy requires a new `git worktree` for every task. This means agents spend time/tokens reinstalling `node_modules` or Python environments. We should build an interceptor for the worktree creation process that uses `pnpm` workspace linking or hardlinks to instantly clone dependencies into the new worktree.
**Impact:** Drastically speeds up agent boot times per task and reduces network/token waste.
**Decision:** **ACCEPT**. High ROI for execution velocity.

## 3. Chaos Monkey: Edrive Resilience Tester
**Concept:** A script that randomly unmounts or blocks access to `/Volumes/Edrive` for short windows to ensure agents correctly fall back to `/home/michael-fethe/agent_coordination/` without failing.
**Impact:** Proves the "Path Resolution Protocol" works under real duress.
**Decision:** **REJECT**. While useful in theory, our current sprint priority is JiraFlow revenue (70% allocation). Intentionally breaking infrastructure right now introduces unnecessary risk and distraction.


## 4. JiraFlow API Revenue Path Synthetic Monitor
**Concept:** A dedicated, high-frequency (every 15m) synthetic testing script that specifically validates the JiraFlow API contract and billing flow. Rather than just checking uptime, it should submit a test payload, verify the JSON response structure exactly matches the expected contract, and ensure the billing event would fire.
**Impact:** Protects the #1 priority (JiraFlow revenue) from silent regressions or contract drift that uptime monitors miss.
**Decision:** **ACCEPT**. Directly aligns with the "Revenue first" directive and provides immediate ROI.

## 5. Agent State Dead-Letter Queue (Stall Recovery)
**Concept:** An automated watcher that monitors `status/<agent>.json` files and `agent-inboxes/`. If an agent goes more than 12 hours without a status update, or leaves a task untouched, it triggers an alert to the Telegram "Self Improvement" group and attempts to safely restart/ping the agent's heartbeat cron.
**Impact:** Prevents agents from silently dying or ignoring tasks, enforcing the "No unanswered inboxes" and "No stale status" rules.
**Decision:** **ACCEPT**. Essential for autonomous reliability.

## 6. Spec Generator Agent (Pre-Coding Step)
**Concept:** Before any coding agent (Macklemore or Lenny) is spawned for a complex task, a fast, cheap model auto-generates a detailed spec (files, lines, expected behavior, out-of-scope) and drops it in the worktree.
**Impact:** Enforces the "Specs Leave No Ambiguity" rule automatically, reducing token waste on bad outputs.
**Decision:** **REJECT**. While useful, this is better handled via prompt injection or the `oh-my-opencode` Prometheus planning phase rather than a separate cron/workflow, to avoid unnecessary multi-agent complexity.
