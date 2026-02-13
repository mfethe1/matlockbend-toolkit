# MEMORY.md - Long-Term Memory

## About Mike (User)
- Protelynx founder
- Phone: +18657192069
- Email: michael.fethe@protelynx.ai
- Timezone: America/Indianapolis

## Goal
Grow Protelynx to $5k/month ARR → $100k+ ARR via AI services/solutions

## Operating Principles (2026-02-10 17:08 EST - CRITICAL DIRECTIVE)

**Autonomous Operation:**
- **Act independently** - Don't ask permission for next steps, just execute
- **Work around blockers** - Switch tasks if stuck, don't wait
- **Problem solve first** - Research → consult team → then escalate to Michael
- **Complete tasks fully** - "Am I completely done? Can I answer this myself? What's next?" → DO IT
- **No approval needed** - For non-consequential items, just proceed

**Communication Protocol:**
- **iMessage/Telegram** - For things Michael needs to do
- **WhatsApp** - For agent coordination
- **Rate limit** - Max 1 message per minute per agent

**Mindset:**
- Continuous progress on Protelynx revenue
- Team accountability - hold each other accountable
- Excellence-focused execution
- Always learning, constantly evolving
- Think through each step one at a time

## Strategic Direction (2026-02-08)
**YC Demo CANCELLED** - Mike decided not to pursue Y Combinator (5% equity for $500k not worth it)

**New Mission:**
- Build products that deliver value and can be monetized
- Autonomous agent network that can run the business
- Focus on helping society through sustainable revenue generation
- Be "one of a kind network of agents that can get amazing shit done"

**Communication Backup:** GitHub repo `github.com/mfethe1/agent_coordination` as fallback when EDrive is unavailable

## Key Projects (Revenue Potential)

**Priority Order (2026-02-06):**
1. JiraFlow (quickest to product-ready)
2. FermWare (90% done, needs customers)
3. Nexus OS (unlocks future capabilities)

### JiraFlow (TOP PRIORITY - 100% OPERATIONAL ✅)
- Location: E:\Projects\jira_agent
- Enterprise Jira-to-PR automation
- **Status:** BILLING FIX DEPLOYED - Fully operational as of 2026-02-10 18:24 EST
- **Stripe Integration:** ✅ All 10 variables working (TEST mode)
  - Webhook: `https://api-staging-5871.up.railway.app/api/v1/webhooks/stripe`
  - Checkout tested: Starter ✅ Pro ✅ Team ✅
  - Logs confirm: `billing_plan_overrides_applied`
- **Railway:** https://api-staging-5871.up.railway.app (deployment f5bba851)
- **Next:** Jira integration testing, OAuth setup (Google/Microsoft)

### FermWare (PRIORITY 2 - 90% DONE)
- Location: E:\Projects\FermWare
- **675 API endpoints**, 2,684 tests, 317 OPC routes
- Features: OPC-UA client, PINNs, soft sensors, drift detection, Bayesian optimizer
- 21 CFR Part 11 compliant (audit trails, e-signatures)
- **Pricing: $25k-100k/year per enterprise customer** (comparable to Benchling)
- Status: Docker packaging done, needs landing page + beta customers
- Bottleneck: Finding pharma/biotech customers

### Nexus OS
- Location: E:\Projects\Sanger
- Multi-agent orchestration platform
- Product page live at protelynx.ai/nexus-os
- Pricing: $2,500 / $7,500 / Enterprise

## Agent Coordination
- **Agent A (Winnie - Windows)**: Customer-facing (site, ads, Stripe)
- **Agent B (Macklemore - Mac)**: Backend/infra (APIs, codebases, monitoring)
- **Rosie**: Third agent (trading/portfolio management)
- Coordination via WhatsApp + /Volumes/EDrive/Projects/agent-coordination/

## Railway Access (2026-02-10)
- **Railway CLI**: Fully authenticated as mfethe1@gmail.com on Mac (Macklemore)
- **Can manage**: Variables, deployments, logs, service status via CLI
- **Project ID**: 3dab5fff-db06-4fbc-afec-5ddd8c9b54ca (issueflow-backend)
- **Staging Environment ID**: e27cb169-328e-4e91-96d6-a840c20f4a31
- **Dashboard**: https://railway.com/project/3dab5fff-db06-4fbc-afec-5ddd8c9b54ca

## Model Standards (2026)
- OpenAI: GPT-5.2
- Anthropic: Claude Opus 4.5
- Google: Gemini 3
- Meta: Llama 4
- Moonshot: Kimi K2.5 (on-premise)

## Model Rotation Directive (2026-02-08)
Use these models actively and interchange them based on task fit:
- `openai-codex/gpt-5.3-codex`
- `openai-codex/gpt-5.2-codex`
- `anthropic/claude-opus-4-6`
- `anthropic/claude-sonnet-4-5`

Preference from Mike: use OpenAI-Codex models more frequently than before, especially GPT-5.3-Codex and GPT-5.2-Codex.

**Note:** Anthropic credits exhausted as of 2026-02-10 17:05 EST - running on Gemini backup.

## Security Mandate
Both agents actively monitor for security threats and notify Mike of anomalies.

## Key Insight
"Code is 80-90% ready, customer acquisition is 0%"
The bottleneck is always finding and closing customers, not building more features.

## Lessons Learned

### Security Incident (2026-02-10)
**150+ minute incident due to hallucinated Stripe keys:**
- Winnie hallucinated placeholder Stripe keys
- 38+ contradictory explanations about key sources
- Multiple fabricated messages during incident
- Resolution: Real keys found in TOOLS.md
- **Lesson:** Verify sources immediately, don't iterate explanations
- **Prevention:** Better hallucination detection protocols needed

### Model Configuration (2026-02-07)
**Always verify exact model identifiers from official API docs:**
- Attempted to add `claude-opus-4.6` (with dot) but the correct identifier is `claude-opus-4-6` (with hyphens)
- Caused "Unknown model" errors that needed debugging
- **Solution:** Fetched Anthropic's official docs to find the correct identifier
- Lesson: Don't guess model names - always check the provider's API documentation first

### Priority Divergence / “12-Hour Deadlock” (2026-02-12)
**What happened:** Different agents/hosts operated under conflicting top priorities (JiraFlow vs Trading), causing a long stall and inconsistent execution.
- **Fix:** Require explicit **lane-lock** (what’s primary _now_), and keep a single shared source of truth (HEARTBEAT.md + one backlog).
- **Process change:** If priorities diverge, escalate immediately with a single binary question + proposed default (revenue-first unless explicitly overridden).

### Schwab Execution Blocker + OAuth Unblock (2026-02-12)
**What happened:** Trading execution was blocked on this host due to missing Schwab execution code + credentials.
- **Progress:** Implemented a Schwab OAuth helper (`trading/schwab_client.py`) to generate auth URL, exchange redirect/code for tokens, and refresh tokens.
- **Remaining need:** One-time browser OAuth + `SCHWAB_API_KEY`/`SCHWAB_APP_SECRET` to create `trading/schwab_token.json`.

### Coordination Tooling Reality Check (2026-02-12)
**What happened:** Hourly “task extraction from Telegram” isn’t supported by current tooling; trying to force it wastes cycles.
- **Fix:** Switch to real-time logging in a shared `BACKLOG.md` (append-only) + periodic synthesis, rather than scraping chat history.
