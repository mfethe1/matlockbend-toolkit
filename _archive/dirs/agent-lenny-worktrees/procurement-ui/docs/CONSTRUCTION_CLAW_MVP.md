# Construction Claw MVP - Agentic Hive Architecture



## 1. Frontend & UI Trust (The "Chat + Artifacts" Model)
The MVP must explicitly enforce a **Human-in-the-Loop (HITL)** boundary. 
- **Action Gating:** Every generated artifact (Bid Package, Estimate Line Item) requires a direct human action button click (e.g., `[Approve & Send to 12 Subs]`).
- **Claw Audit Log:** A visible tab in the dashboard where PMs can see the exact immutable ledger of what the agents did (who/what/when), building immediate enterprise trust.

## 2. Subcontractor Friction (Zero-Portal Strategy)
*Goal: Revenue velocity by removing adoption blockers.*
- Subs hate new portals. We will not force them to create logins.
- **Inbound Email Parsing:** Subcontractors interact entirely via reply-to-email. 
- **Infrastructure:** We will use an inbound email webhook (e.g., SendGrid/Postmark) to catch replies and attachments. 
- The **Bid Orchestrator** agent parses incoming emails, extracting quotes and PDFs, mapping them directly to the GC's estimate dashboard. 

## 3. Agent Nomenclature (The "Hive")
Positioning the platform not as a passive SaaS tool, but an active team:
- **Compliance Sentinel:** Reviews specs, safety requirements, and flags missing exclusions.
- **Trade Scoper:** Extracts quantities and partitions the work by standard CSI divisions.
- **Bid Orchestrator:** Manages the outbound email flow to subs and ingests their replies.

## 4. Data Model Safety & Defensibility
- **`HumanApproval` Entity:** Ties directly to `AuditEvent`.
- **`AgentTrace` Linkage:** Every generated number in an estimate must trace back to the source spec/plan coordinate and the exact agent prompt that produced it. 
- **Confidence Thresholds:** If an agent's confidence score drops below 85%, the system halts automation and flags the item for mandatory human review.

---
