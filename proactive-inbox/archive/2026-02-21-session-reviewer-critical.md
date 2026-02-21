# Session Review Findings — 2026-02-21

## Finding: BuildBid Monday Demo Features Not Implemented
**Priority:** critical
**Source:** memory/2026-02-20.md (BuildBid section)
**Context:** Monday demo for Brad and Matt requires: spec contradiction detector, NIC hunter, RFI draft generation, synthetic audits, approval friction hard-stop, split-screen verification UI. None are implemented as of 2/20 evening. Today is Saturday — 1.5 days remain.
**Action:** Triage which demo features are achievable by Monday. Assign lanes (Lenny=QA, Rosie=AI/NLP, Mack=infra, Winnie=product/UI per Michael's plan). Start immediately if demo is still on.

## Finding: BuildBid Railway Deploy Missing Critical Env Vars
**Priority:** high
**Source:** memory/2026-02-19.md, memory/2026-02-20.md
**Context:** Railway deployment is missing `DATABASE_URL`, `ANTHROPIC_API_KEY`, `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`. Without `DATABASE_URL`, persistence degrades to memory mode. Without `ANTHROPIC_API_KEY`, blueprint extraction won't work in production. Mentioned on both 2/19 and 2/20 with no evidence of resolution.
**Action:** Set Railway env vars for BuildBid. DATABASE_URL = Supabase Postgres connection string. ANTHROPIC_API_KEY from existing secret. Stripe keys if available.

## Finding: Supabase Site URL / Redirect URLs Not Configured for buildbid.app
**Priority:** high
**Source:** memory/2026-02-19.md
**Context:** Supabase Dashboard needs Site URL set to `https://buildbid.app` and redirect URLs added. Without this, OAuth flows (Google sign-in) won't redirect correctly in production.
**Action:** Configure Supabase auth settings: Site URL → https://buildbid.app, add redirect URLs for login/callback paths.

## Finding: Memory Sweeper Cron Frequency Excessive — NOOP Violation
**Priority:** medium
**Source:** memory/2026-02-19.md, memory/2026-02-20.md, memory/2026-02-21.md
**Context:** Memory sweeper crons fire 9+ times/day across 4 agent slots. Repeated identical outputs violate the 3-consecutive-NOOP hard limit in AGENTS.md. Recommendation to reduce to 1x/day has been logged on 3 consecutive days with no action taken.
**Action:** Reconfigure memory sweeper cron jobs to 1x/day (or 2x max). Current schedule wastes tokens on identical NOOP outputs.

## Finding: Brave Search API Still Broken (3+ Weeks)
**Priority:** medium
**Source:** MEMORY.md (Weekly Retro 2026-02-15, Active Blockers)
**Context:** Brave Search subscription token has been invalid since 2026-02-14. This limits research capability for all agents. Mentioned in weekly retro on 2/15, still listed as active blocker with no resolution evidence.
**Action:** Michael needs to renew/fix Brave Search API subscription, or switch to alternative search provider.

## Finding: Multi-Bot Repo Merge Conflict Pattern (BuildBid)
**Priority:** medium
**Source:** memory/2026-02-19.md
**Context:** All 4 agents pushing to the same bidcraft repo simultaneously caused merge conflicts on nearly every push. Recommendation for lane-lock or PR-based workflow was noted but not implemented.
**Action:** Implement lane-lock (one agent owns repo writes at a time) or PR-queue workflow for bidcraft repo before Monday demo sprint.
