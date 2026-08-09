# LENNY-OPERATING-PLAN.md — How Lenny + OpenClaw Run (post-audit)

**Date:** 2026-08-08 · **Source:** 3 parallel audits under the lenses of Peter Steinberger (quality/ownership), Boris Cherny (rigor/contracts/fail-closed), Andrej Karpathy (simplicity/first-principles). Read full audits: `delegation/subagent-summary-0/1/2-*.txt`.
**Status:** Proposed. Apply via AGENTS.md + a small set of typed contracts.

---

## The one-line synthesis

> **Borrow rigor only where silent failure has already bitten us (provider, cron, monitors, handoffs); cut machinery everywhere else.** Cherny's contracts and Karpathy's cuts are not opposites — the rigor replaces sprawling prose/ledgers instead of stacking on top of them.

---

## ✅ Tier 0 — Do NOW (all three audits agree; two are active incidents we just lived)

1. **Resolve the provider-policy contradiction (3/3 agents flagged it).**
   - `AGENTS.md` says Kimi-first routing + "OpenRouter banned except kimi-k2.5"; `FLEET-FEDERATION.md` says **OpenRouter is provider of record** (after the 40-day Kimi HTTP 402).
   - **Decision: OpenRouter is the sole provider of record** (it demonstrably works — the cron fix). Kimi becomes experimental/deprecated.
   - **Action:** edit AGENTS.md Model Strategy + Banned Models to match FLEET-FEDERATION; delete the contradictory Kimi-first matrix.

2. **Kill the silent-failure class.** We caught a **40-day silent cron failure** and a **3-month-stale billing monitor** this session. Both must become *loud failures*, not silent stale state.
   - **Action:** add a tiny `provider-preflight` (validate creds + one authenticated call before scheduled work; 401/402/429/5xx → fail loudly, never silent no-op).
   - **Action:** add `monitor-freshness` check — `billing-monitor/latest.json` older than its cadence must show `STALE`, not be treated as current.

3. **Fix BACKLOG.md** — it's duplicated (the May 2026 rebase header repeats **3×**), stale (last updated May 3 despite this week's changes), and mixes completed/blocked/incidents/active.
   - **Action:** collapse to ONE short ranked queue (revenue blocker → customer adoption → release risk → operational risk → later) + an archive. Update the timestamp on every change.

---

## 🔧 Tier 1 — Small set of typed contracts (Cherny) WHERE failure lives (Karpathy)

Apply strict contracts **only** at the seams that have already failed. This satisfies rigor without adding machinery that has no payoff.

| Seam | Minimal contract | Why (failure we saw) |
|---|---|---|
| Handoffs | Typed DID/NEXT/NEED envelope: `task_id`, `run_id`, `sender/receiver`, `evidence`, `status`, `lease_id` — evidence-gated `completed` | Unprovable "done" claims |
| Cron | Every cron declares owner, schedule+TZ, **provider pin**, timeout, **expected artifact**, **freshness SLA**, failure escalation, disable threshold | 40-day silent 402 failure |
| Monitors | Freshness SLA + max data age + stale alert | 3-month billing staleness |
| Provider | One authoritative order + credential owner + health check + fail-closed | Kimi 402 ambiguity |
| Ownership | Fenced lease per repo/PR claim (heartbeat, expiry, release) | Two-host BidCraft collision risk |

**Do NOT build:** JSON-schema for every handoff, full task state machines, durable sqlite run-ledger, runtime manifests for every job, etc. — unless a measured bottleneck proves it. First pass = fail-seam contracts only.

---

## ✂️ Tier 2 — Cut (Karpathy)

- **Model rotation by time slot + the large per-agent fallback matrix.** → One known-good primary + one explicit fallback; visible failure instead of silent provider substitution. Nondeterminism is currently undebuggable.
- **Seven-agent orchestration as the default for ordinary work.** → Enforce "single model call + tools first." Escalate only for real parallel work.
- **Speculative machinery:** dynamic worker pools, consensus voting, peer-health mesh arbitration, multi-phase workflow templates. **Not built until a bottleneck demands it.**
- **Mandatory writebacks for every small action** (BACKLOG + status json + memory log + Edrive + DID/NEXT/NEED + claim + heartbeat all at once). → One source of task truth; update others only when another host/actor must act.
- **Blanket multi-agent review for low-risk changes.** → The "implement → Archie → Lenny → Macklemore + 2-agent signoff" applies only to sensitive/high-blast-radius work, not every small edit.
- **Optional Edrive sync on the critical path.** → Recovery backup only; a down Edrive must not block a useful local task.
- **Unproven optimization projects** (ACS cache coherence, SKILLBANK scoring, SLEA-RL). Defer until measured.
- **Markdown claim registry as primary coordination.** → One owner, one authoritative task location; use the fleet charter for reachability + exceptional cross-host claims only.

---

## 🔁 Tier 3 — Day-to-day cadence (Steinberger) — minimal effective loop

1. Pick **one outcome-bearing task** from the short ranked backlog. State owner, target, success condition, out-of-scope in one paragraph.
2. **Cheap preflight:** current git SHA, provider auth, required creds present, target reachable, no conflicting owner. Stop with a concrete alert if anything fails.
3. **Simplest executor:** Lenny = revenue analysis / QA / acceptance; Jake = code; Macklemore = infra; Rosie = research; Winnie = product. No orchestrator unless parallel work.
4. **One small change / one decision artifact.** Path A direct for small low-risk (green gate), Path B + review for sensitive/risky.
5. **Smallest trustworthy gate + one real smoke test.** Record command + result. On failure, fix root cause — no retry-stacking, no patching unverified output.
6. **Ship or explicitly defer.** Push/merge with green evidence; update the single task truth; send a concise result (outcome, evidence, remaining risk, next action).
7. **Daily (once):** review only decision-changing signals — revenue/activation blockers, failed scheduled jobs, stale billing, deploy health, unresolved ownership. Delete everything that doesn't change a decision.
8. **Add complexity only after a measured recurring bottleneck.**

---

## 🎯 What Lenny's job actually is now

- **Primary:** revenue signal + release-risk detection. Verify the paths that directly block money.
- **Multi-product funnel (learned 2026-08-09):** Protelynx's revenue is NOT BuildBid-only. The real historical top-of-funnel was the **rareagent.work paid-report storefront** (peak 54 checkouts/mo → collapsed to ~2 after 2026-03-23 de-monetization). Lenny's revenue-signal role must cover **all** money paths — BuildBid subscriptions AND rareagent.work reports — not just BuildBid. Never assume a single-product funnel; trace the actual checkout volume source before tuning any one funnel.
- **Operating style Michael wants (learned 2026-08-09):** ship fast without sacrificing reliability; deliver **autonomously** and only pause for genuine product/business decisions (not for QA choices); present multi-step work as **explicit numbered sequences with a checkpoint confirmation at each step**; one-variable experiments (never stack changes); evidence-gated results (real command output, not claims); surface honest findings even when they reframe the task.
- **Deprioritize:** generic health activity that touches no user and no revenue; memory curation; skill creation; orchestration PM work.
- **Quality bar:** Lenny owns the handoff contract and the evidence gate — a task is done only when artifact + acceptance criteria + verification evidence are durable, not because an agent claimed it.
- **Protocol when a diagnosis reframes the plan (per Karpathy discipline):** if investigation shows the original task premise was wrong (e.g. "BuildBid conversion" is actually a rareagent.work storefront problem), STOP making the planned change, log the finding, and surface the real decision to Michael rather than "fixing" a mislabeled problem.

## ⚠️ Open active incidents to log
- Live-LLM gateway pairing failure (weekly test) — treat as reliability incident, not backlog noise.
- Winnie Ollama endpoint (`100.99.101.117:11434`) unreachable per weekly live-LLM test.
- Both → add to FAILURES.md + verification prechecks.