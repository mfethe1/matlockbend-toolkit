# CAB Execution Roadmap — 2026-03-11
**Date:** 2026-03-11  
**Source:** CAB + existing `BACKLOG.md` BuildBid priorities  
**Intent:** Convert CAB findings into an execution order that can be handed directly to swarm/code agents without losing existing backlog history.

---

## Executive Summary

The CAB outcome implies a simple rule: **do not scale feature work until the trust envelope is closed**. That means the first wave is not net-new product surface area; it is the set of controls that prevent silent drift, unauthorized scope exposure, packet confusion, and unverifiable revisions.

The recommended ship order is:

1. **Wave 0 — Security + release control hardening**
2. **Wave 1 — Subcontractor workflow closure**
3. **Wave 2 — Packet versioning + revision traceability**
4. **Wave 3 — Connector loop closure + operational reliability**
5. **Wave 4 — QA, launch gates, and go-live evidence**

This preserves momentum on BuildBid while aligning execution to CAB risk posture: **trust, then workflow, then scale**.

---

## Wave Structure

### Wave 0 — Security + Release Control Hardening (P0)
**Why first:** CAB risk is highest if subcontractor distribution or agent-assisted mutations can happen without tight control, auditability, and release gates.

**Scope**
- Close auth / tenant / share-view escape hatches on all subcontractor-facing and agent-adjacent routes.
- Enforce HITL proposal envelope for estimate mutations before wider workflow rollout.
- Establish blocking release gate criteria for security regressions.
- Convert “best effort” checks into hard pass/fail gates in CI/release checklist.

**Primary deliverables**
- Security acceptance checklist for subcontractor flows, share links, packet exports, and mutation endpoints.
- HITL approval contract documented and enforced.
- Release gate document with blocker semantics.

**Exit criteria**
- No unauthorized contractor/customer escalation from subcontractor views.
- No direct mutation path bypassing proposal/approval flow.
- All critical auth/RLS/security route tests green.
- CAB blocker list reduced to zero for security-class findings.

---

### Wave 1 — Subcontractor Workflow Closure (P0)
**Why second:** There is already partial subcontractor/ITB infrastructure. CAB priority should be to make the live path complete instead of leaving disconnected “coming soon” islands.

**Scope**
- Wire estimate page invite action into the actual flow.
- Persist outreach state to server DB instead of local-only placeholders.
- Ship outreach status/history timeline + query endpoints.
- Replace “Coming Soon” subcontractor management panel with live workflow surface.

**Primary deliverables**
- End-to-end invite flow from estimate detail to persisted invite record.
- Operator-visible status timeline for sent/viewed/responded states.
- Live subcontractor management panel tied to real data.

**Exit criteria**
- User can invite subcontractors from the main estimate workflow.
- Invite state survives refresh/session/device changes.
- Timeline and statuses reflect real lifecycle events.
- No orphaned localStorage-only behavior remains in production path.

---

### Wave 2 — Packet Versioning + Revision Diff / Traceability (P0)
**Why third:** CAB repeatedly points toward trust and defensibility. If packet revisions are not versioned and diffable, downstream subs, PMs, and auditors cannot tell which scope changed or why.

**Scope**
- Add packet version identity and immutable revision metadata.
- Generate revision diffs between packet versions.
- Surface scope delta / revision reason / actor / timestamp.
- Prepare audit-ready export trail for packet distribution and downstream disputes.

**Primary deliverables**
- Versioned bid packet model.
- Revision diff UI/API primitives.
- Traceability ledger for packet publication, delta exports, and acknowledgements.

**Exit criteria**
- Every issued packet has a stable version identifier.
- Users can compare current packet vs previous packet and inspect changed scope.
- Audit trail includes who changed what, when, and what version was sent.
- Impacted subcontractors can be mapped to a specific revision.

---

### Wave 3 — Connector Loop Closure + Operational Reliability (P1)
**Why fourth:** CAB wants loop closure, not just connector presence. “Connected” is meaningless unless sync state, health, and downstream reconciliation are explicit and testable.

**Scope**
- Close loop on QBO / Outlook / Procore connector reliability and sync visibility.
- Ensure connector status is actionable, not decorative.
- Add failure-state traceability and operator remediation path.
- Prioritize QuickBooks invoice/bill flows only after audit + versioning groundwork is ready.

**Primary deliverables**
- Connector health/status evidence view.
- Sync event logging with retry/remediation path.
- Loop-closure checklist proving that external actions reconcile back into BuildBid state.

**Exit criteria**
- Every connector has visible healthy/degraded/error state.
- Sync failures are queryable and attributable.
- External document/financial actions resolve back to internal records with traceable IDs.
- No “stub present but loop incomplete” connector can pass release gate.

---

### Wave 4 — QA Gates, Launch Readiness, and Release Evidence (P0 release gate)
**Why final:** CAB sign-off should come from evidence, not optimism.

**Scope**
- Formalize QA gates across security, subcontractor workflow, revisions, and connectors.
- Add release checklist with blocker/waiver handling.
- Require evidence artifact for each gate before launch.

**Primary deliverables**
- CAB go/no-go checklist.
- QA matrix covering happy path, abuse path, regression path, and rollback path.
- Release evidence bundle references.

**Exit criteria**
- All mandatory gates pass.
- Evidence artifacts exist for each gate.
- Any waiver is explicit, owned, and time-boxed.
- CAB can approve launch with a defensible paper trail.

---

## Release Gates

### Gate A — Security / Scope Control
Must pass before any expanded subcontractor rollout.
- Auth enforced on all subcontractor-facing APIs
- Share token/view enforcement verified
- Tenant isolation verified for connector credentials and packet access
- HITL approval gate enforced for estimate mutations

### Gate B — Workflow Completion
Must pass before claiming subcontractor production readiness.
- Estimate → invite → persistence → tracking path works end to end
- “Coming Soon” placeholders removed from core subcontractor flow
- Timeline/status history reflects real state transitions

### Gate C — Packet Integrity
Must pass before revision-heavy usage or live bid packet distribution.
- Stable version IDs generated
- Revision diffs available
- Traceability ledger records actor / timestamp / delta / recipients
- Scoped delta exports do not leak unrelated project data

### Gate D — Connector Loop Closure
Must pass before finance/inbox integrations are promoted.
- Connector status is queryable
- Sync logs show success/failure causality
- External action IDs reconcile to BuildBid records
- Retry/remediation path exists for degraded connectors

### Gate E — QA / Launch Approval
Final launch gate.
- Security regression suite green
- Critical workflow regression suite green
- Packet/revision tests green
- Connector loop-closure verification green
- Manual operator smoke test complete

---

## Suggested Ownership by Wave

| Wave | Primary owner | Supporting lanes |
|---|---|---|
| Wave 0 — Security + release control | Lenny / Macklemore | QA, backend |
| Wave 1 — Subcontractor closure | Winnie / Macklemore | frontend, backend, QA |
| Wave 2 — Packet versioning + traceability | Macklemore | backend, frontend, QA |
| Wave 3 — Connector loop closure | Macklemore | backend, QA |
| Wave 4 — QA + release evidence | Lenny | all lanes |

---

## Suggested Execution Cadence

- **Sprint slice 1:** Wave 0 + Wave 1 start in parallel only where security controls are prerequisite-complete.
- **Sprint slice 2:** Wave 1 completion + Wave 2 implementation.
- **Sprint slice 3:** Wave 3 loop closure and operational hardening.
- **Sprint slice 4:** Wave 4 evidence collection and CAB re-review.

---

## CAB Translation Rule for Swarm

When dispatching workers, use this priority heuristic:

1. **Anything that affects trust boundaries, scope exposure, or approval enforcement goes first.**
2. **Anything that closes a user-visible but partial subcontractor path goes second.**
3. **Anything that makes revisions auditable/versioned goes third.**
4. **Anything that touches external connectors must prove loop closure, not just connectivity.**
5. **Nothing is “done” unless it passes the corresponding release gate with evidence.**
