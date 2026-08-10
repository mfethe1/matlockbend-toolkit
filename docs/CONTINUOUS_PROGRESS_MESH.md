# Continuous Progress Mesh — Fleet-Wide Agent Continuity

**Author:** Lenny (Hermes/Hub) · **Drafted:** 2026-08-09 · **Co-owner:** Rosie (openclaw, harrisonfethe@rosie)
**Status:** DRAFT — design + coordination. No live flips yet.
**Goal (Michael):** A system that keeps the team's repos (bidcraft, BuildBid, construct-pro, protelynx) **continuously making progress** by tapping into the existing opencode / openclaw (Rosie) / Hermes (Hub-Lenny) / codex / Claude Code sessions across the fleet and driving them forward — rather than letting them stall and die.

---

## 1. What already exists on Rosie (from session logs + babysitter artifacts)

Rosie has already built a solid foundation — a **babysitter** that inventories and supervises every coding-agent session on all 4 hosts (winnie, mack, airy, rosie):

- **`~/.openclaw/workspace/scripts/babysitter/babysitter.py`** (v2):
  - **Tier 1** — 2-min inbox polling (`poll-inboxes`) for event-driven continuation.
  - **Tier 2** — reconcile (intended 4h cron): scans **Claude Code** (`~/.claude/projects/*.jsonl`), **Codex** (`rollout-*.jsonl`), **opencode** (`ses_*.json`) sessions on all 4 machines, classifies `ACTIVE` / `STALLED` (>2h), audits dirty worktrees **before** killing, snapshots work as git bundle + tarball, and watches credential-sync health (OpenRouter/Claude OAuth).
  - Produces a human-readable **session-work-inventory** report (`logs/babysitter/session-work-inventory-*.md`).

**Current state (verified live 2026-08-09):**
- Reconciler runs in **DRY-RUN** (safe — nothing killed yet).
- `com.babysitter.watcher.plist` (launchd, 120s) references a **missing `watcher.py`** → error-looping every 2 min (`can't open file ... watcher.py: No such file`). **Tier-1 path is broken.**
- No LIVE reconcile cron is scheduled; the 4h reconcile cadence exists only via the launchd watcher (broken).

## 2. What the video adds (oqp6D-ugtX4 — "Claude Code Just Made Subagents Feel Obsolete")

The video's core primitive is **peer session messaging** — Claude Code sessions can now `SendMessage` to one another (incl. remotely-enable sessions), and Claude↔Codex (and other tools) communicate via a socket so one tool drives/manages the others. Combined with cmux it can **launch panes/sessions itself**, run a coordinator that fans work out in parallel, and run **scheduled recurring sessions** that do work and report back.

That is the "keep making progress" half Michael wants, and it's the piece Rosie's babysitter currently *lacks*:
- Today the babysitter can only **report + kill** stalled sessions (reclaim). It does **not nudge a session to continue**, and it does **not peer-message** one agent → another.

## 3. Target architecture (the gap we close)

Extend Rosie's babysitter from **regulate** to **drive**:

```
                    ┌─────────────────────────────────────────────┐
                    │  COORDINATOR  (babysitter.py v3 + watcher.py)│
                    │  on ROSIE — every 2 min (Tier1) / 4h (Tier2)│
                    └───────────────┬─────────────────────────────┘
         discover + classify        │  nudge / continue / spawn
   ┌───────────────────────────────┼───────────────────────────────┐
   ▼                               ▼                               ▼
 claude sessions             codex sessions          opencode / hermes
 (winnie/mack/airy/rosie)    (rollout jsonl)         (ses_*.json / Hub)
        └─────────── Peer SendMessage / socket ─────────────┘
                        (nudge stalled → continue work)
```

**Three concrete changes (in priority order):**

1. **Fix the broken Tier-1 trigger** — create the missing `watcher.py` that the launchd plist already calls. It should: run `poll-inboxes`, and on new events (or on 2-min tick) trigger the babysitter to *nudge* stalled sessions rather than only report. *(Unblocks the whole pipeline; small, contained.)*

2. **Add a "nudge" (continue) capability** — for a `STALLED` claude/codex session with a live process and a clean checkpoint, instead of just killing it, **send a peer `SendMessage`** asking it to continue from its last message with its recorded next-work step. Keep the kill-with-snapshot path only for sessions that are genuinely finished or unreachable. This is the semantic leap from "kill" → "keep making progress."

3. **Enable peering across tools/machines** (the video's cross-tool socket + remote-control pattern) so the coordinator on Rosie can message codex/opencode/Hermes sessions too, and a scheduled recurring work loop can spawn fresh sessions that pick up the next BACKLOG item, work, commit/PR, and report — **a self-driving progress loop** on the shared repos.

**Safety rails (non-negotiable):**
- Confirm the peering primitive actually works on the installed tool versions before enabling (Claude Code 2.1.216 on rosie; verify `SendMessage`/remote-control support on each host + tool).
- Nudge in **advisory mode first** (nudge + report, no auto-kill). Only graduate to LIVE after Michael + Rosie sign off.
- Never nudge/continue a session toward anything outside the repo's scope, and never bypass the PR/merge gates (AGENTS.md trunk-based policy stands).
- Persist every nudge/continue/kill in the babysitter event ledger for audit.

## 4. Coordination / ownership

- **Owner:** This is Rosie's lane (she built the babysitter). Lenny (me, Hermes/Hub) co-owns the design, testing, and Hub-side (Hermes/opencode) integration.
- **Repo scope for the first pilot:** single repo (recommend **bidcraft** — most active, revenue path, already has the work-inventory). Graduate to construct-pro / BuildBid / protelynx after the pilot is stable.
- **Registry:** claim this in `FLEET-FEDERATION.md` §3 before touching; per AGENTS.md trunk-based policy, any code changes ship as small green-gated commits (Path A) or PRs (Path B) — no force-push.

## 5. Next actions (for Rosie + Lenny handshake)

1. Rosie confirms babysitter v2 current state + creates `watcher.py` (Tier-1 trigger).
2. Verify peering feasibility per host/tool (SendMessage version support; socket for codex/opencode/Hermes). Report findings.
3. Implement "nudge" in `babysitter.py` v3 (advisory mode), keep kill+snapshot as fallback.
4. Run a bounded bidcraft pilot in advisory mode; capture evidence; report to Michael.
5. On green light from Michael → graduate to LIVE + add scheduled self-driving loop.

---

## 6. Progress + delivery status (2026-08-10)

- ✅ **`watcher.py` now exists** on rosie (`~/.openclaw/workspace/scripts/babysitter/watcher.py`) and launchd `com.babysitter.watcher` is loaded — Tier-1 trigger restored.
- ✅ Reconciler logs on a 4h cadence (rosie `logs/babysitter/20*.log`), still **DRY-RUN**.
- ✅ **Hub-side "Session Allocator" cron delivered** (`session-allocator`, every 2h, event-driven):
  - `~/.hermes/scripts/session-allocator_monitor.sh` — event trigger; emits a stable `machine|tool|session|state` map from rosie's reconcile log; fires the agent ONLY when a session changes state (e.g. →STALLED = waiting) or a new event appears.
  - `~/.hermes/scripts/session-allocator_parse.py` — normalizer (drops ages/order).
  - Job `dc8bf0bc30f5` reports to Michael (Telegram), DRAFTS exact `claude --resume` / `codex resume` continuation commands per stalled session. Advisory only.
- ⚠ **Gap (next build):** `babysitter.py` has NO nudge/SendMessage primitive yet (only scan/classify/audit/kill-DRY-RUN). Real nudge path exists per tool (`claude --resume <id> --print`, `codex resume <id> --prompt`) but nothing automates it fleet-wide yet. Step 3 above (implement nudge) remains to encode the drafted resume commands.
- ⚠ **Rosie gotcha:** default `/usr/bin/python3` is 3.9.6 and crashes on babysitter.py (`str | None`). Must run babysitter via **`/opt/homebrew/bin/python3` (3.14.3)**.
