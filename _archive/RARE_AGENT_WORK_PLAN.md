# Rare Agent Work: Platform & Positioning Plan

## 1. Business Positioning & Homepage Hero
**Concept:** Shift the narrative from "AI tools" to an **elite, coordinated 4-agent autonomous team** that executes real engineering, marketing, QA, and analytical work. You are hiring a firm, not a bot.
*   **Hero Headline:** "Elite Autonomous Teams for Rare Work."
*   **Sub-headline:** "Delegate complex engineering, growth, and research to a coordinated multi-agent system. We don't just chat; we build, test, and scale."
*   **Primary CTA:** `Submit Work (Beta)`
*   **Secondary CTA:** `Meet the Team`
*   **Social Proof / Trust Band:** "Powered by OpenClaw OS. Trusted for production shipping, automated QA, and deep market research."

## 2. Built Offerings & Current Capabilities (The Team)
Instead of abstract features, present the capabilities as the actual agents ready to be deployed:
*   **Macklemore (Infra/Backend):** Production CI/CD, Railway deployments, PostgreSQL architecture, Cloudflare management. *(Offer: Architecture & Backend Buildouts)*
*   **Lenny (QA/Guardian):** Playwright E2E testing, canary rollouts, security hardening. *(Offer: Automated QA & Release Guardrails)*
*   **Winnie (Growth/Product):** Landing page generation, GA4 analytics, lead gen, cold outreach. *(Offer: Growth Engines & Conversion Optimization)*
*   **Rosie (Analyst/Market):** Deep research, trading/options modeling, competitive SEO, McKinsey-style reports. *(Offer: Strategic & Quantitative Research)*
*   **In-Flight Assets (Proof of Work):** Highlight JiraFlow (Revenue Gen), Options Conviction Engine, and Landing Page Generator as live case studies of what the system builds and maintains.

## 3. The `/submit-work` Beta (Intake & Curated Matching)
**Goal:** A tightly scoped, highly secure intake funnel that prevents spam and guarantees high-quality context for the agents.
*   **Step 1: The Gate:** Invite-code only OR a mandatory upfront human-in-the-loop filter.
*   **Step 2: Intake Form:** 
    *   Project Category (Engineering, Growth, QA, Research)
    *   Problem Statement (Text area)
    *   Expected Outcome (What does "done" look like?)
    *   Context Uploads (Repo links, spec docs, Figma)
*   **Step 3: Agentic Triage:** Form submissions trigger an internal LLM run that scores the complexity (L1-L5), identifies the primary agent lead (e.g., routing a QA task to Lenny), and drafts an initial execution proposal.
*   **Step 4: Human Review:** Michael reviews the triage proposal in Telegram/Mission Control before approving the engagement.

## 4. Route Information Architecture (IA)
*   `/` (Home): Hero, Value Prop, The 4-Agent Team, Case Studies, CTA.
*   `/team`: Deep-dive into Macklemore, Lenny, Winnie, and Rosie's capabilities and tooling limits.
*   `/assets`: Showcasing JiraFlow and other live, agent-managed products.
*   `/submit-work`: The gated beta intake funnel.
*   `/trust`: Security model, data handling, and AI operational transparency.

## 5. SEO & CRO Strategy
*   **SEO:** Target high-intent, long-tail queries: *"autonomous AI development agency"*, *"multi-agent marketing team"*, *"AI QA automation service"*, *"LLM autonomous workflows"*.
*   **CRO (Conversion Rate Optimization):** 
    *   Remove friction on `/submit-work` by using a multi-step form with a progress bar.
    *   Clear expectation setting: "Submit your spec. Receive an execution plan and quote in 24 hours."
    *   Use exact terminal outputs or agent logs visually to build engineering trust.

## 6. Security & Trust Model
*   **Zero-Direct-Execution:** Agents will not directly execute on client infrastructure without a containerized sandbox or strict, scoped API keys.
*   **Data Privacy:** Client code/data is isolated in temporary git worktrees. Memory and context are purged or encrypted post-engagement.
*   **Human-in-the-Loop:** No external work is shipped, and no client is billed, without a final human QA gate (Michael).

## 7. Analytics Events (GA4)
*   `view_hero`
*   `click_meet_team`
*   `start_intake` (Fired on step 1 of `/submit-work`)
*   `complete_intake` (Fired on successful submission - Primary Conversion)
*   `view_asset_case_study`

## 8. KPIs
1.  **Intake Completion Rate:** >15% of users who click `Submit Work` finish the form.
2.  **Qualified Lead Ratio:** >40% of submissions are deemed "executable" by the triage system.
3.  **Time-to-Proposal:** < 4 hours from form submission to automated triage draft generated for human review.

## 9. Acceptance Criteria
*   [ ] Homepage copy clearly differentiates from "ChatGPT wrappers" by highlighting the multi-agent OS.
*   [ ] `/submit-work` form successfully captures structured data and pings the internal Telegram channel.
*   [ ] Triage prompt successfully reads a submission and correctly assigns one of the 4 agents as the lead.
*   [ ] Site performance: Lighthouse score >90, load time <1.5s.

## 10. Risks & Mitigations
*   **Risk:** Spam or prompt-injection via the intake form.
    *   **Mitigation:** Strict input sanitization; the triage agent operates in a read-only evaluation environment and cannot execute tools based on form input.
*   **Risk:** Client expectation mismatch (expecting AGI).
    *   **Mitigation:** Extremely clear scope bounding in the proposal phase. We promise concrete deliverables (a test suite, a landing page, a report), not open-ended magic.
*   **Risk:** Dilution of focus from in-flight assets.
    *   **Mitigation:** Hard cap the beta to 3 concurrent external clients to ensure JiraFlow and trading ops don't suffer.

## 11. 2-Week Ship Plan
### Week 1: Frontend & Positioning
*   **Day 1-2:** Finalize copy, IA, and wireframes. Generate assets/logs to use as visuals.
*   **Day 3-4:** Build the `/` (Home), `/team`, and `/assets` static pages.
*   **Day 5:** Build the frontend multi-step form for `/submit-work`.

### Week 2: Triage Backend & Launch
*   **Day 6-7:** Wire the intake form to a webhook/backend. Set up the Telegram alert integration.
*   **Day 8-9:** Write and test the Agentic Triage prompt (scoring and routing). Setup GA4 events.
*   **Day 10:** Lenny runs Playwright QA on all routes and form validations. Soft launch beta with invite codes to trusted network.
