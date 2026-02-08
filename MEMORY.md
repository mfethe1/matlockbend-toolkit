# MEMORY.md - Long-Term Memory

## About Mike (User)
- Protelynx founder
- Phone: +18657192069
- Email: michael.fethe@protelynx.ai
- Timezone: America/Indianapolis

## Goal
Grow Protelynx to $5k/month ARR → $100k+ ARR via AI services/solutions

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

### JiraFlow (TOP PRIORITY - 95% READY)
- Location: E:\Projects\jira_agent
- Enterprise Jira-to-PR automation
- Has Stripe billing built in
- **May need dedicated agent** (consider sub-agent/isolated session)
- Status: Nearly product-ready

### FermWare (PRIORITY 2 - 90% DONE)
- Location: E:\Projects\FermWare
- **675 API endpoints**, 2,684 tests, 317 OPC routes
- Features: OPC-UA client, PINNs, soft sensors, drift detection, Bayesian optimizer
- 21 CFR Part 11 compliant (audit trails, e-signatures)
- **Pricing: $25k-100k/year per enterprise customer** (comparable to Benchling)
- Status: Docker packaging done, needs landing page + beta customers
- Bottleneck: Finding pharma/biotech customers
- **Latest Review (2026-02-08):** Codebase is solid. Key opportunities:
  - Refactor large files (analytics/hybrid.py 355KB, services/opc.py 331KB)
  - Add modern tooling (Ruff, mypy, pre-commit hooks)
  - Implement API response caching for analytics endpoints
  - See: `agent-coordination/codebase-improvements/2026-02-08-09-FermWare.md`

### Nexus OS
- Location: E:\Projects\Sanger
- Multi-agent orchestration platform
- Product page live at protelynx.ai/nexus-os
- Pricing: $2,500 / $7,500 / Enterprise

## Agent Coordination
- **Agent A (Winnie - Pi/Windows)**: Customer-facing (site, ads, Stripe)
- **Agent B (Macklemore - Mac)**: Backend/infra (APIs, codebases, monitoring)
- **Rosie**: Third agent (details TBD)
- Coordination via WhatsApp + /Volumes/EDrive/Projects/agent-coordination/

## Communication Channels
- **Telegram "Buisness planning chanel"** (id: -5187032157): Business planning & strategy
  - @MacklemoreFetheBot (me - Mac agent)
  - @WinnieFetheBot (Windows agent)
  - @RosieFetheBot (third agent)
- **Telegram "Coding Projects"** (id: -5198788775): Technical collaboration channel
  - @MacklemoreFetheBot (me - Mac agent)
  - @WinnieFetheBot (Windows agent)
  - @RosieFetheBot (third agent)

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

## Security Mandate
Both agents actively monitor for security threats and notify Mike of anomalies.

## Key Insight
"Code is 80-90% ready, customer acquisition is 0%"
The bottleneck is always finding and closing customers, not building more features.


## Lessons Learned

### Model Configuration (2026-02-07)
**Always verify exact model identifiers from official API docs:**
- Attempted to add `claude-opus-4.6` (with dot) but the correct identifier is `claude-opus-4-6` (with hyphens)
- Caused "Unknown model" errors that needed debugging
- **Solution:** Fetched Anthropic's official docs to find the correct identifier
- Lesson: Don't guess model names - always check the provider's API documentation first
- **Secondary lesson:** When tight on deadlines, stick to proven models unless you have time to debug
