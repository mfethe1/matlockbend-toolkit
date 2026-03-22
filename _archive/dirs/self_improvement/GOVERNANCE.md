# GOVERNANCE.md - Operating Protocols (2026-02-13)

## 1. The Lane-Lock Protocol (Anti-Deadlock)

**Problem:** Conflicting agent priorities or host divergence (e.g., JiraFlow vs. Trading) causing paralysis.
**Solution:** Establish a single "Lane-Lock" priority that overrides all others until cleared or explicitly shifted.

### Rules:
1.  **Single Source of Truth:** The `HEARTBEAT.md` file (or `self_improvement/TODO.md` for long-running) defines the active Lane-Lock.
2.  **Override Authority:** If an agent detects a conflict between their local directive and the Lane-Lock, the Lane-Lock wins.
3.  **Revenue First:** In the absence of a specific Lane-Lock, the default priority is always **Revenue Generation** (e.g., sending invoices, outreach, fixing checkout).
    *   *Tie-Breaker:* If Task A is "Refactor Code" and Task B is "Email Prospect", Task B wins.

## 2. Default-Approve Policy (Operator Bottleneck Fix)

**Problem:** Agents waiting indefinitely for human approval on routine or reversible tasks.
**Solution:** Assume approval after a timeout for defined low-risk actions.

### Protocol:
If a task requires approval (e.g., sending emails, deploying non-critical updates):
1.  **Request:** Send the request via the appropriate channel (Telegram/WhatsApp).
2.  **Timer:** Start a 2-hour timer.
3.  **Action:**
    *   **If Approved:** Execute immediately.
    *   **If Denied:** Stop and wait for instructions.
    *   **If Silence (>2h):** Execute the **Safe Subset** (Default Action).

### Safe Subsets (Examples):
*   **Outreach:** Send to top 3 prospects instead of batch of 50.
*   **Code:** Merge to `dev` branch instead of `main`.
*   **Infra:** Restart the specific failing service instead of the whole server.

## 3. Binary Escalation Standard

**Problem:** Open-ended questions lead to decision fatigue and delays.
**Solution:** Force all escalations into a binary format with a default.

### Format:
> **ISSUE:** [Brief description]
> **OPTION A:** [Action A]
> **OPTION B:** [Action B]
> **DEFAULT:** [Action A/B] (Will execute in 2h if no reply)

**Example:**
> **ISSUE:** JiraFlow email list ready (50 prospects).
> **OPTION A:** Send all 50 now.
> **OPTION B:** Send 5 test emails, wait for stats.
> **DEFAULT:** Option B (sending in 2h).

## 4. Coordination Rhythm
*   **Winnie:** Customer/Revenue (Frontend, Stripe, Outreach).
*   **Macklemore:** Infrastructure/Code (Backend, APIs, DevOps).
*   **Rosie:** Process/Analysis (Governance, Strategy, Deep Work).
*   **Sync:** **Tasks live in `agent-coordination/BACKLOG.md`**. `HEARTBEAT.md` defines the active Lane-Lock.

## 5. File-First Coordination (Anti-Chat-Drift)
**Problem:** chat coordination drifts, gets lost, and is hard for agents to parse.

**Rules:**
1. **BACKLOG is canonical:** `agent-coordination/BACKLOG.md` is the source of truth for tasks/blockers/next actions.
2. **Chat is for alerts only:** Telegram/WhatsApp should link back to the backlog or request a binary decision.
3. **One checkpoint per turn:** Each agent appends a single checkpoint line:
   - DID / NEXT / NEED
4. **Failure → lesson:** If we hit a repeatable failure mode, we add a short failure lesson into SkillBank (SkillRL-Lite).
