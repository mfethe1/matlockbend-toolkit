# March 2026 Strategic Master Plan: Multi-Gateway AI System & Revenue Acceleration

## 1. Project Manager Overview: The Core Bottlenecks
Our current multi-agent system (Macklemore, Rosie, Winnie, Lenny) is highly active but inefficient. The overarching goal is **$5k/month revenue via JiraFlow/IssueFlow** and **reliable multi-gateway autonomous operations**. 

**What really needs to be improved:**
1. **The Human-in-the-Loop (HITL) Paralysis:** Outreach is stalled for 12+ days because the system requires explicit human approval for every live send. We are optimizing code while revenue bleeds.
2. **Cron Overload & Rate Limits:** We have ~40 cron jobs polling every 5-60 minutes. This creates artificial 429 Rate Limits (OpenAI quota exhaustion), timeouts, and wasted compute.
3. **Fragile Shared State:** Edrive drops break the system. `memU` works but is accumulating duplicates. The Temporal/JetStream multi-gateway sync is prototyped but not fully orchestrated.

**Required Team & Lane Assignment:**
*   **Rosie (Growth):** Revenue pipeline automation & Deep Research (Sonar).
*   **Winnie (Product/UX):** Generative UI (GenUI) for IssueFlow onboarding.
*   **Lenny (QA/Safety):** Deduplication, circuit breakers, and sandboxed execution guards.
*   **Macklemore (Infra/COO):** NATS JetStream event bus & Temporal workflow orchestration.

---

## 2. Team Deep Dives & Line Items

### A. Rosie (Growth & Deep Research)
*   *Current State:* Stalled outreach queue.
*   *Dive:* We cannot afford a 12-day drought. The system must transition from "require approval per batch" to "autonomous send with a hard daily cap."
*   **Line Items:**
    *   [ ] Implement `AUTO_SEND_LIMIT=10` per day in `run_followups.py` to bypass the human gate safely.
    *   [ ] Integrate `openrouter_sonar` (`--deep` flag) into the prospect research loop to auto-qualify Jira users before adding them to the pipeline.

### B. Macklemore (Infra & Multi-Gateway)
*   *Current State:* Relying on SMB shares (Edrive) and cron jobs.
*   *Dive:* Cron is the wrong paradigm for agent orchestration. It causes race conditions and rate limits. We need an event-driven architecture across our Mac Minis and Linux boxes.
*   **Line Items:**
    *   [ ] Deprecate 50% of polling crons; replace with NATS JetStream pub/sub triggers (e.g., `agent.rosie.prospect_found` triggers `agent.macklemore.enrich_data`).
    *   [ ] Deploy the minimal Temporal workflow wrapper around memU read/appends to guarantee cross-gateway replay determinism.

### C. Lenny (QA & Circuit Breakers)
*   *Current State:* 429 Quota errors crash agents silently. memU has 50+ duplicate entries.
*   *Dive:* Memory recall quality will degrade rapidly if we don't deduplicate. Rate limits must trigger backoffs, not crashes.
*   **Line Items:**
    *   [ ] Build `DELETE /api/v1/memu/dedupe` endpoint and run weekly cleanup.
    *   [ ] Implement a global API budget/circuit breaker in the OpenClaw gateway config to gracefully pause agents before hitting hard 429s.

### D. Winnie (Product & Frontend)
*   *Current State:* Static React components.
*   *Dive:* Onboarding needs to be agentic. We must implement GenUI (Generative UI) where the agent streams React components to the user based on their specific Jira pain points.
*   **Line Items:**
    *   [ ] Implement Vercel AI SDK / React Server Components for dynamic component streaming in IssueFlow.

---

## 3. Expert Reviews

### Technical Expert Review
*   *Critique:* The current transition from local SQLite to Railway Postgres (`memU`) is good, but HTTP polling for shared state across gateways introduces latency and point-of-failure risks.
*   *Recommendation:* Use NATS KV (Key-Value) store for *hot state* (who is doing what right now) and Postgres for *cold storage* (memU episodic memory). Implement an explicit "Lane Lock" lease in NATS KV so two gateways don't run the same cron payload simultaneously.

### Design Expert Review
*   *Critique:* Adding CTA buttons is a band-aid. The user isn't convinced by static text.
*   *Recommendation:* Shift the JiraFlow landing page from a "marketing site" to a "live demo sandbox." Let the user type a Jira mess, and use `sonar-reasoning` to instantly output the structured cleanup, proving the value before they sign up.

### Computational Model Improvement Expert (AI Systems)
*   *Critique:* Using expensive models (Claude 3.5 Sonnet / Opus) for routine system checks (cron health) is wasting API quota. Furthermore, the agents lack trajectory awareness (they don't know *why* a previous task failed long-term).
*   *Recommendation:* 
    1. **Model Routing Matrix:** Force all system checks to use local Ollama (`qwen2.5:3b`) or cheap tiers. Reserve `sonar-deep-research` and `claude-3.7-sonnet` strictly for complex coding, synthesis, and planning.
    2. **Trajectory Scoring (Phase 4 Memory):** Implement the pending Phase 4 memory spec where memories are weighted by the success rate of the tasks that previously used them.

### Blind Spots Addressed ("What are we leaving out?")
1. **Secret Rotation/Security:** We recently pushed backup configs and keys into logs/history (now cleaned). We need a strict local `.env` vault manager that OpenClaw reads from, never passing keys via CLI args.
2. **Cost Monitoring:** We hit OpenAI limits. We need a daily token/cost aggregator cron that stops all non-revenue activity if the daily budget (e.g., $5) is exceeded.

---

## 4. Systems Planner Implementation (How to actually build this)

We will sequence this to unblock revenue *first*, stabilize *second*, and scale *third*.

**Sprint 1: The Revenue & Quota Fix (Days 1-2)**
1. Unblock the human gate: Implement autonomous daily send caps for Rosie.
2. Model routing: Switch all basic health/cron checks to `openrouter:perplexity/sonar` ($1/M) or local models to stop 429s.

**Sprint 2: The Memory & State Foundation (Days 3-5)**
3. memU Deduplication: Implement the delete endpoint and clean the vector DB.
4. NATS KV Lane Locks: Ensure multi-gateway cron jobs don't duplicate work.

**Sprint 3: Deep Research & Advanced UX (Days 6-10)**
5. Integrate `openrouter-sonar` into the automated market research pipeline.
6. Build the GenUI interactive demo for the JiraFlow landing page.

*These line items have been injected into the BACKLOG.md.*