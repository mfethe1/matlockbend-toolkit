# AgentCloud: Skills Gap Analysis
_Analyst: Rosie | Date: 2026-03-22 | Status: Complete_

---

## Overview

This analysis maps what skills our top 3 ICPs need against what we have vs. what we're missing. Output: a prioritized 90-day build list.

---

## ICP Skills Demand Map

### ICP #1: Small Construction Firms

| Skill Need | Priority | Have (OpenClaw)? | Production-Ready? | Gap Level |
|-----------|----------|-----------------|------------------|-----------|
| Estimate review / scope gap check | P0 | Partial (summarize skill) | ❌ No construction context | HIGH |
| After-hours lead capture + auto-respond | P0 | ✅ Telegram + message tool | ✅ Yes | LOW |
| Subcontractor notice drafting | P0 | Partial (general drafting) | ❌ No construction templates | MEDIUM |
| Contract risk flagging | P0 | Partial (summarize) | ❌ No legal/contract prompts | HIGH |
| Schedule delay analysis | P1 | ❌ None | ❌ | HIGH |
| Procore/Buildertrend connector | P1 | ❌ None | ❌ | HIGH |
| Daily job site update digest | P1 | Partial (cron + summarize) | ⚠️ Needs config | MEDIUM |
| OSHA compliance reminder cron | P2 | ✅ cron-retry skill | ⚠️ Needs construction context | MEDIUM |
| Bid comparison helper | P2 | Partial (web-fetch + analysis) | ❌ | MEDIUM |
| Crew communication routing | P2 | ✅ Telegram multi-channel | ⚠️ Needs templates | LOW |

### ICP #2: Small Legal Practices

| Skill Need | Priority | Have (OpenClaw)? | Production-Ready? | Gap Level |
|-----------|----------|-----------------|------------------|-----------|
| Deadline / court date cron alerts | P0 | ✅ cron-retry skill | ⚠️ Needs legal context config | MEDIUM |
| Document summarization (depositions, contracts) | P0 | ✅ summarize skill | ✅ Yes (PDF support) | LOW |
| Secure client communication channel | P0 | ✅ Telegram + NemoClaw | ⚠️ Needs HIPAA/priv config | MEDIUM |
| Matter intake automation | P0 | Partial (message tool) | ❌ No intake flow | HIGH |
| Client status update auto-response | P0 | ✅ Telegram bot | ⚠️ Needs matter-context memory | MEDIUM |
| Routine letter/draft generation | P1 | ✅ General drafting | ⚠️ Needs legal templates | MEDIUM |
| Billable time capture prompts | P1 | Partial (cron) | ❌ No billing integration | HIGH |
| Clio/MyCase connector | P1 | ❌ None | ❌ | HIGH |
| Conflict check (client name search) | P2 | Partial (qmd search) | ❌ No matter DB integration | HIGH |
| Retainer agreement drafting | P2 | Partial (general drafting) | ❌ No legal templates | MEDIUM |

### ICP #3: Property Management

| Skill Need | Priority | Have (OpenClaw)? | Production-Ready? | Gap Level |
|-----------|----------|-----------------|------------------|-----------|
| 24/7 tenant FAQ bot | P0 | ✅ Telegram bot | ✅ Yes (knowledge base config) | LOW |
| Maintenance request routing | P0 | ✅ Telegram + message routing | ⚠️ Needs workflow config | MEDIUM |
| Lease renewal reminder cron | P0 | ✅ cron-retry | ⚠️ Needs calendar config | MEDIUM |
| Balance/account inquiry response | P0 | Partial (data lookup) | ❌ No AppFolio integration | HIGH |
| Showing scheduling (calendar booking) | P1 | Partial (gog calendar) | ⚠️ Needs tenant-facing flow | MEDIUM |
| Vendor quote coordination | P1 | Partial (email + Telegram) | ❌ Needs workflow | MEDIUM |
| AppFolio/Buildium connector | P1 | ❌ None | ❌ | HIGH |
| Tenant onboarding automation | P2 | Partial | ❌ No templates | MEDIUM |
| Eviction notice workflow | P2 | Partial (document drafting) | ❌ Legal templates missing | MEDIUM |

---

## Skills Inventory: What We Have

### Production-Ready (Deploy Now)

| Skill | Notes |
|-------|-------|
| **Telegram multi-channel** | Full bot deployment, groups, topics, inline buttons |
| **Discord multi-channel** | Full bot deployment, threads |
| **Document summarize** | PDF, text, URLs — works well |
| **Web search + fetch** | Real-time research, competitor lookup, market data |
| **Cron jobs / reminders** | Via cron-retry skill; reliable scheduling |
| **Memory (memU)** | Semantic search, 14-365 day retention |
| **NemoClaw local inference** | nemotron-3-nano, qwen3-distilled via Ollama |
| **General drafting** | Letters, summaries, reports — general purpose |
| **Image analysis** | Peekaboo / image tool for site photos |
| **Google Calendar (gog)** | Read/write calendar events |
| **Gmail (gog)** | Read/send email via agent |
| **Notion** | Read/write notes |
| **GitHub integration** | For SaaS/tech vertical |

### Partial / Needs Configuration

| Skill | What's Missing |
|-------|---------------|
| **Lead capture flow** | Needs structured intake form + CRM routing |
| **Daily digest cron** | Works, but needs vertical-specific prompt templates |
| **Knowledge base search (qmd)** | Needs data loading for each tenant's industry context |
| **Secure channel config** | NemoClaw works; needs HIPAA compliance documentation |

### Missing (Must Build)

| Skill | Priority | Complexity | Notes |
|-------|----------|-----------|-------|
| **Construction skill pack** | P0 | Medium | Prompts + templates + context for estimating, scopes, contracts |
| **Legal skill pack** | P0 | Medium | Prompts + templates for deadlines, intake, drafting |
| **Property management skill pack** | P1 | Low | Tenant FAQ, maintenance routing templates |
| **Procore connector** | P1 | High | API integration for project data |
| **Clio/MyCase connector** | P1 | High | API integration for matter/client data |
| **AppFolio connector** | P2 | High | API integration for property/tenant data |
| **Structured intake flow** | P0 | Medium | Conversational form → structured data → CRM/Notion |
| **CRM write-back (basic)** | P0 | Medium | Write captured leads to Notion/Airtable/Google Sheets |
| **Contract risk analyzer** | P1 | Medium | Specialized prompt chain for contract clause flagging |
| **Billing time capture** | P2 | Medium | For legal vertical |

---

## Prioritized 90-Day Build List

### Month 1 (Days 1-30): Launch Blockers
_Goal: Be deployable for first 3 construction and 2 legal customers_

| # | Build Item | Owner | Why It Blocks Launch |
|---|-----------|-------|---------------------|
| 1 | **Construction Skill Pack v1** | Mack/Rosie | Can't sell to construction without it; needs prompts, scope templates, contract flag patterns |
| 2 | **Legal Skill Pack v1** | Mack/Rosie | Same — legal vertical requires deadline tracking, intake, doc summary templates |
| 3 | **Structured Intake Flow** | Mack | Lead capture → structured JSON → write to Notion/Sheets; needed for all verticals |
| 4 | **Tenant Provisioning Script** | Mack | One-command Docker deploy; without this we can't onboard customers at all |
| 5 | **Memory Configuration Templates** | Rosie | Each skill pack needs pre-configured memory categories (projects, contacts, deadlines) |
| 6 | **NemoClaw Security Config** | Mack | HIPAA/privacy-ready config for legal + healthcare; document what we handle and don't |

### Month 2 (Days 31-60): Conversion + Retention
_Goal: Turn first customers into case studies; start legal vertical seriously_

| # | Build Item | Owner | Why Now |
|---|-----------|-------|---------|
| 7 | **Property Management Skill Pack v1** | Rosie | Third vertical unlocks; low complexity, high repeatability |
| 8 | **Procore Connector (read-only)** | Mack | Construction customers on Procore need project data in-agent; read-only first |
| 9 | **Contract Risk Analyzer** | Mack/Rosie | Construction + legal P0; flag high-risk clauses in uploaded docs |
| 10 | **Grafana Monitoring Dashboard** | Mack | Need per-tenant health visibility before we hit 10 customers |
| 11 | **Billing Meter → Stripe** | Mack | Can't scale without automated billing |
| 12 | **Customer Health Check Cron** | Lenny | Weekly automated check per tenant: uptime, memory health, bot connectivity |

### Month 3 (Days 61-90): Scale + Enterprise Unlock
_Goal: Double customer count; unlock Slack/Teams for enterprise path_

| # | Build Item | Owner | Why Now |
|---|-----------|-------|---------|
| 13 | **Slack Integration (Phase 2)** | Mack | Opens enterprise deals; construction firms with >50 employees often use Slack |
| 14 | **Clio/MyCase Connector (read-only)** | Mack | Legal customers on Clio (most are); matter context unlocks deeper value |
| 15 | **White-Label Config** | Mack | MSP channel partner model; resellers want their brand |
| 16 | **SaaS/Tech Skill Pack v1** | Rosie | Fourth vertical; GitHub + CI + support routing — large potential market |
| 17 | **Finance/Trading Skill Pack v1** | Rosie | Michael's domain (ORATS, options analysis); high-value customers, strong WTP |
| 18 | **Skill Pack Customization via Chat** | Mack | Let customers describe tweaks in natural language; reduces support burden |

---

## Quick-Win Skills (Ship in Week 1, No Build Required)

These can be deployed immediately using existing OpenClaw capabilities with just configuration:

1. **After-hours lead capture** — Telegram bot + intake prompt + Notion write-back (2 hrs to configure)
2. **Document summarize for legal** — PDF upload + summarize skill (already works; needs prompt tuning)
3. **Daily digest cron** — cron-retry + digest prompt template (1 hr to configure per tenant)
4. **Deadline reminder bot** — Google Calendar read + cron alert to Telegram (2-3 hrs)
5. **Tenant FAQ bot** — Knowledge base (Notion docs) + Telegram bot (2 hrs)

**These quick-wins can be used as demo capabilities for sales conversations before skill packs are formally built.**

---

## Skill Pack Architecture Spec

Each skill pack should include:

```
/skill-packs/
  construction/
    SKILL.md                 # Core instructions, persona, rules
    prompts/
      estimate-review.md     # Prompt template for estimate analysis
      contract-flag.md       # Contract clause risk detection
      scope-writing.md       # Subcontractor scope generation
      schedule-analysis.md   # Schedule delay risk analysis
    workflows/
      lead-capture.json      # Intake → Notion flow
      daily-digest.json      # Morning summary cron
    knowledge/
      construction-glossary.md
      common-clauses-risks.md
      osha-quick-reference.md
  legal/
    SKILL.md
    prompts/
      deadline-monitor.md
      intake-flow.md
      document-summary.md
      letter-drafting.md
    knowledge/
      court-date-rules.md
      common-motions.md
```

---

## 90-Day Resource Requirements

| Resource | Needed For | Estimate |
|----------|-----------|---------|
| Mack (infra/dev) | Provisioning, connectors, billing, monitoring | ~60% time |
| Rosie (research/content) | Skill pack prompts, knowledge bases, templates | ~30% time |
| Winnie (product/GTM) | Landing page, outreach sequences, onboarding copy | ~40% time |
| Lenny (QA) | Tenant isolation testing, health check suite | ~20% time |

---

## Success Metrics at 90 Days

| Metric | Target |
|--------|--------|
| Skill packs shipped | 3 (Construction, Legal, Property) |
| Paying customers | 5-10 |
| Time to provision new tenant | < 15 minutes |
| Agent uptime SLA achieved | >99% |
| Customer-reported hours saved/week | >5 hrs avg |
| NPS / customer satisfaction | >8/10 |
