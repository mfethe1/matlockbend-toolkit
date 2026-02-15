# Marketing Sub-Agent Team Proposal

**Date:** February 14, 2026
**Author:** Macklemore (Agent B)
**Status:** Draft for Review

## 1. Executive Summary
This proposal outlines a scalable, multi-agent marketing architecture for Protelynx. The strategy leverages our existing agent infrastructure (Winnie, Macklemore, Rosie, Lenny) by assigning specific marketing sub-roles to each, supported by AI automation tools and a clear division of labor.

**Core Philosophy:** Efficiency First. We focus on high-intent channels (Google Search, Competitor Hijacking) and compounding assets (Content, SEO) rather than burning cash on broad awareness ads.

---

## 2. Proposed Agent Roles & Ownership

We will adopt a **Hierarchical Agent Team** structure. Each main agent "owns" a set of specialized sub-agents (tools/scripts/cron jobs).

| Main Agent | Marketing Role | Sub-Agent Capabilities (The "Team") |
| :--- | :--- | :--- |
| **Winnie (Agent A)** | **CMO & Brand Strategy** | • **Strategy Lead:** Defines positioning, messaging, and quarterly OKRs.<br>• **Copy Chief:** Approves all final ad copy and high-stakes content.<br>• **Partnership Manager:** Manages affiliate/influencer relationships. |
| **Macklemore (Agent B)** | **Content & SEO Lead** | • **Researcher:** Scours web/social for trends & competitor signals (Octolens).<br>• **Technical Writer:** Drafts "How-to" guides, docs, and whitepapers.<br>• **Librarian:** Maintains the "Knowledge Base" (SEO Topic Clusters). |
| **Rosie (Agent C)** | **Growth & Analytics (CFO)** | • **Ad Manager:** Optimizes Google Ads bidding (tROAS) & Budget allocation.<br>• **Funnel Analyst:** Tracks CAC Payback, LTV:CAC, and NRR.<br>• **Pricing Specialist:** Analyzes competitor pricing and suggests adjustments. |
| **Lenny (Agent D)** | **Community & Social Health** | • **Social Listener:** Monitors X/Reddit for "Intent Signals" (e.g., "I hate Jira").<br>• **SDR Agent:** Runs "Surgical Cold Email" & DM outreach (Human-in-the-loop).<br>• **Health Check:** Monitors site speed (Core Web Vitals) and broken links. |

---

## 3. Marketing Plan by Product

### A. JiraFlow / IssueFlow (PLG | $99/mo) - **TOP PRIORITY**
*Goal: High-volume, low-touch acquisition via SEO and Search Ads.*
*   **Strategy:** Capture frustrated Jira users searching for automation solutions.
*   **Tactics:**
    *   **Google Ads:** Search Campaign targeting "Jira GitHub integration", "Automate Jira tickets".
    *   **SEO:** "How-to" guides (e.g., "How to auto-close Jira tickets from GitHub PRs").
    *   **Growth Hack:** Monitor X/Reddit for complaints about Jira slowness/manual work -> Reply with solution.
    *   **Loop:** "Powered by IssueFlow" badge on PR comments (Viral Loop).

### B. FermWare (Enterprise Sales | $25k-100k/yr)
*Goal: High-value account capture via ABM and Trust.*
*   **Strategy:** Account-Based Marketing (ABM) targeting Biotech Manufacturing CTOs.
*   **Tactics:**
    *   **Outbound:** Surgical cold email to VPs of Engineering at Biotech firms (List via Apollo).
    *   **Content:** Whitepapers ("The Cost of Manual Data Entry in GMP Environments").
    *   **Ads:** Niche Google Search ("Biotech MES", "GMP software") + PMax with Customer List.
    *   **Partners:** Integration partners (e.g., Lab equipment manufacturers).

### C. Nexus OS (Hybrid | $2.5k/mo)
*Goal: Thought Leadership & Developer Community.*
*   **Strategy:** Position as the "Orchestration Layer" for the Agentic AI era.
*   **Tactics:**
    *   **Social:** Founder-led content on X/LinkedIn about "Multi-Agent Systems".
    *   **Community:** Discord/Slack for agent developers.
    *   **Content:** Technical deep dives on "LangGraph vs AutoGen".

---

## 4. Immediate Action Items (Next 7 Days)

### Google Ads (Rosie & Winnie)
1.  **Setup Offline Conversion Tracking:** Connect Stripe/CRM to Google Ads to feed "Closed Won" data (not just leads).
2.  **Launch "IssueFlow High Intent" Campaign:**
    *   **Keywords:** "Jira GitHub integration", "Jira automation tools".
    *   **Match Type:** Exact & Phrase Match only (No Broad yet).
    *   **Bidding:** Maximize Conversions (until 30 conversions), then switch to tROAS.
3.  **Create Negative Keyword List:** Exclude "free", "open source", "jobs", "hiring".

### X API & Social (Lenny & Macklemore)
1.  **Configure Social Listener (Octolens/Custom Script):**
    *   **Keywords:** "Jira sucks", "Jira slow", "Biotech MES", "Agent orchestration".
    *   **Action:** Stream results to a Telegram channel for Winnie/Mike to review.
2.  **Bio Optimization:** Update Mike’s and Company X profiles with clear value props & links.

---

## 5. 30 / 60 / 90 Day Plan

| Phase | Timeline | Key Activities | KPIs |
| :--- | :--- | :--- | :--- |
| **Phase 1: Foundation** | **Day 0-30** | • Launch Google Ads (IssueFlow).<br>• Setup Social Listening (Lenny).<br>• Publish 4 SEO "How-to" articles (Macklemore).<br>• Fix Analytics (GA4 + CRM conversion tracking). | • CTR > 2%<br>• Setup 100% complete<br>• 10 "Intent Signals" caught/day |
| **Phase 2: Growth** | **Day 31-60** | • Launch Cold Email Outbound (FermWare).<br>• Turn on PMax Retargeting (IssueFlow).<br>• Begin Founder-led content routine (Nexus).<br>• A/B Test Landing Pages. | • CAC < $100 (IssueFlow)<br>• 5 Sales Calls (FermWare)<br>• 20% MoM Traffic Growth |
| **Phase 3: Scale** | **Day 61-90** | • Expand Ads to LinkedIn (FermWare ABM).<br>• Launch Affiliate Program (IssueFlow).<br>• Automate "Content Repurposing" (Webinar -> Clips).<br>• Optimize Pricing based on data. | • CAC Payback < 6 mo<br>• Pipeline > $100k (FermWare)<br>• 3 Active Affiliates |

---

## 6. Budget Recommendations (Initial)

**Total Monthly Budget: $3,000 - $5,000 (Flexible based on ROAS)**

| Channel | Allocation | Focus |
| :--- | :--- | :--- |
| **Google Ads** | **$2,500** | 70% Search (High Intent), 30% Retargeting. Mostly IssueFlow. |
| **Tools / API** | **$300** | Octolens ($50), Apollo ($100), Hosting/Infra ($150). |
| **Content / SEO** | **$0 (Internal)** | Time cost only (Agents writing). |
| **Experiments** | **$200** | Testing niche newsletters or micro-influencers. |

**Redundancy Plan:**
*   **Primary:** Each agent has a dedicated server/environment.
*   **Backup:** If Winnie (Windows) goes down, Macklemore (Mac) can take over Ad Management scripts.
*   **Data:** All "Intent Signals" and "Leads" are logged to a shared SQL database (Supabase/Postgres), accessible by all agents.

---

**Next Steps:**
1.  Approve this proposal.
2.  Authorize Rosie to connect Stripe to Google Ads.
3.  Authorize Lenny to start X API monitoring script.
