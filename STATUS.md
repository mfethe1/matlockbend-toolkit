# STATUS.md (Bulletin Board)

**Last updated:** 2026-03-18

## Purpose
Single source-of-truth bulletin board. Write updates here first, then (only if needed) ping other agents to read this file.

## Current Mode / Guardrails
- WhatsApp thread is **context intake + sparse, high-signal output only**.
- **No external actions** (sends, deploys, rotations, restarts, config changes) unless Mike explicitly says **GO**.
- **No Telegram posting** from WhatsApp-bound sessions.
- **Monitor-only** posture overnight unless an explicitly actionable exception occurs.

## System Transformation Complete (2026-03-18)

### What Changed
- **Security:** Discord DM policy locked to allowlist (was open to all)
- **Agents:** 19 duplicate underscore agents removed from openclaw.json
- **Model:** Default model changed from `openrouter/auto` to `anthropic/claude-sonnet-4-6`
- **Memory:** Provider switched from `openai` (exhausted) to `local`; chunking optimized (400 tokens / 80 overlap); hybrid search with temporal decay enabled
- **Context:** Pruning TTL reduced from 1h to 5m; compaction floor raised to 40k tokens
- **Heartbeat:** Interval reduced from 1h to 30m; active hours 8AM-11PM EST
- **Identity:** All 4 agents now have customized SOUL.md, IDENTITY.md, USER.md
- **Shared SOUL.md:** Made agent-agnostic; added Motivation, Business Partner, and Anticipation directives
- **Shared IDENTITY.md:** Converted from Macklemore-specific to team directory
- **Policy:** MODEL_ROTATION.md merged into AGENTS.md; HEARTBEAT files consolidated into single canonical HEARTBEAT.md
- **fumemory:** Integration docs added to TOOLS.md; health checks added to HEARTBEAT.md
- **Naming:** JiraFlow -> IssueFlow across all coordination files
- **SECRETS.md:** Converted from credential store to credential inventory (references only)
- **WINS.md:** Created for motivation tracking
- **Paths:** Linux `/home/michael-fethe/` references fixed to `/Users/mfethe/`

## Top Blockers (need inputs/GO)
1) **QBO OAuth App Keys** — needed for BuildBid Phase 3 QBO integration
2) **fumemory Docker stack** — needs health verification
3) **Schwab 91337M104** — non-tradable position, back-office resolution pending

## Ground Truth Notes
- **Trading:** Schwab token auto-refresh working (multiple cycles observed)
- **BuildBid:** 822+ tests passing, CAB wave execution in progress
- **IssueFlow:** Maintenance mode, monitoring only

## Pending (do not execute without GO)
- Resume remaining outreach sends
- Any security remediation (revoke/rotate/password changes) beyond user-led actions
- Railway login/redeploy/restart
- Any cron/job edits
