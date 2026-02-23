# Self-Improver Findings — 2026-02-22

## Improvement: Fix stale OpenClaw module references / Category: cron
Current: Some cron jobs (e.g., Marketing, X/Twitter) are failing with `ERR_MODULE_NOT_FOUND` for `send-BZpj7pKG.js` because the gateway module cache is stale after an update.
Proposed: Perform a full `openclaw gateway restart` to clear the module cache and update internal references to current hashes (e.g., `send-B2L_LPsH.js`).
Effort: low

## Improvement: Harmonize shared SOUL.md and AGENTS.md / Category: docs
Current: The shared docs in the coordination root (`/Volumes/Edrive/Projects/agent-coordination/`) have stale path references (referencing `/Users/mfethe/...`) and lack the NOOP/timeout discipline and NOOP hard limits present in the local `AGENTS.md`.
Proposed: Update shared `SOUL.md` to use the dual-path resolution pattern (`EDrive-1` then `Edrive`) and backport NOOP/timeout discipline from Lenny's local `AGENTS.md` to the shared template for all agents to adopt.
Effort: medium

## Improvement: Implement Dual-Key Failover for memU / Category: pattern
Current: memU auth key expiry (401 error) currently blocks all 4 agents until manual rotation by Michael or Lenny, creating a system-wide bottleneck.
Proposed: Implement the "Fallback-Key Ring" pattern distilled in SkillBank: sweep scripts should maintain `active` and `standby` keys. If 401 is detected on active, automatically retry with standby and trigger a key rotation/propagation task to repair the active key.
Effort: medium

## Improvement: Sub-agent Task Scoping and Timeouts / Category: skill
Current: Sub-agents frequently time out or fail on complex "build demo" tasks (e.g., `bidcraft-demo-build`) because the tasks are too broad for a single run or exceed the default timeout.
Proposed: Update `AGENTS.md` with a "Sub-agent Scoping Rule": complex builds must be decomposed into atomic sub-tasks (e.g., "Build UI", "Setup DB", "Write Tests") or spawned with an explicit `timeoutSeconds: 600`+ and intermediate "checkpoint commits" to preserve progress.
Effort: low

## Improvement: Lane-Lock for BidCraft Repository / Category: workflow
Current: Multi-bot concurrent pushes to the `bidcraft` repo are causing frequent merge conflicts and CI failures, wasting compute and tokens.
Proposed: Implement a "Lane-Lock" protocol for high-velocity repos: only one agent holds the "Write Lock" for a specific branch or file-set at a time, or all changes must be submitted via PR for a designated "Commiter" agent to merge.
Effort: medium

## Improvement: Consolidate Memory Sweeper Frequency / Category: workflow
Current: Memory sweeper crons fire 9+ times/day across 4 agent slots (Macklemore, Rosie, Winnie, Lenny), often producing identical NOOP outputs on quiet days.
Proposed: Reduce frequency to 1x/day per agent (rotating) or a single daily team-wide sweep, unless specific "State Change" triggers (e.g., a deployment or failure) are detected.
Effort: low

## Improvement: Final audit of model references in cron payloads / Category: cron
Current: Some cron job messages still reference the invalid model `google-antigravity/gemini-3.1-pro`, causing execution failures.
Proposed: Audit and patch all cron job JSON payloads in the workspace to ensure they use only verified models (`google-antigravity/gemini-3-flash`, `anthropic/claude-opus-4-6`, etc.).
Effort: low

## Improvement: Complete proactive-inbox documentation / Category: docs
Current: `proactive-inbox/README.md` contains TODO/FIXME placeholders in the agent description table.
Proposed: Complete the documentation with current agent roles and responsibilities to ensure the proactive system is well-documented for future self-improvement runs.
Effort: low
