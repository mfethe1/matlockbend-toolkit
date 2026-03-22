# CAB Wave Prompts — Codex + Gemini
**Purpose:** Copy-paste prompts for focused wave execution aligned to CAB decisions.  
**Date:** 2026-03-11

Use these prompts as **single-concern task briefs**. Each prompt assumes the agent should inspect the current repo state first, stay within named files it discovers, and produce evidence-backed changes only.

---

## 1) Security Hardening Prompt

### Codex
```text
You are implementing CAB Wave 0 security hardening for BuildBid.

Goal:
Close trust-boundary risks in subcontractor-facing, share-link, and agent-adjacent flows before broader release.

Priorities:
1. Find routes, helpers, and UI paths involved in subcontractor access, share-token views, estimate mutations, and connector credential use.
2. Verify auth, tenant isolation, allowed_view enforcement, and mutation approval boundaries.
3. Patch any direct-write or privilege-escalation gaps.
4. Add or tighten tests for abuse paths, not just happy paths.
5. Produce a concise evidence summary of what was hardened and what remains blocked.

Non-negotiables:
- No weakening existing auth checks.
- No mock-only fixes for production-path security.
- Prefer explicit deny behavior over permissive fallback.
- If estimate mutations exist, they must route through proposal/approval semantics rather than direct execution.

Deliver:
- Code changes
- Focused regression/security tests
- Short DID / NEXT / NEED note with file list and evidence
```

### Gemini
```text
Act as a senior security/reliability engineer reviewing and hardening CAB Wave 0 for BuildBid.

Task:
Audit the current repo for subcontractor view enforcement, share-token restrictions, tenant-scoped connector access, and estimate mutation control. Implement the minimum safe set of changes needed so the release can pass a security gate.

Focus on:
- unauthorized view escalation
- tenant credential mismatch
- direct mutation paths bypassing approval
- insecure fallback defaults
- missing regression tests on critical abuse paths

Output requirements:
- explain the trust boundary model you enforced
- list changed files
- list tests added/updated
- call out any unresolved blocker that should remain a CAB blocker
```

---

## 2) Subcontractor Workflow Closure Prompt

### Codex
```text
You are implementing CAB Wave 1: subcontractor workflow closure.

Goal:
Turn partially wired subcontractor/ITB features into a complete production path.

Required outcomes:
- estimate page invite action uses the real flow
- outreach data persists to server-side storage
- timeline/history endpoints show lifecycle state
- any “Coming Soon” subcontractor management placeholder in the core workflow is replaced with a live panel or a clearly integrated real view

Instructions:
- Start by finding all estimate-detail subcontractor actions, invite APIs, persistence tables/migrations, and existing tracking UI.
- Reuse existing ITB/invite infrastructure where possible.
- Remove local-only placeholders from production behavior.
- Add tests that prove state survives refresh and that status/history is queryable.

Deliver:
- implementation
- tests
- brief operator walkthrough of the finished flow
```

### Gemini
```text
Act as a product-minded implementation reviewer for CAB Wave 1.

Mission:
Close the subcontractor workflow loop so BuildBid can truthfully claim an end-to-end invite and tracking flow.

Audit and improve:
- entry point from estimate page
- server persistence for outreach/invites
- status history timeline
- operator visibility into sent/viewed/responded state
- removal of disconnected “coming soon” UX in the core path

Produce:
- implemented changes
- a short summary of the before/after flow
- any product gap that still prevents production readiness
```

---

## 3) Packet Versioning + Audit Prompt

### Codex
```text
You are implementing CAB Wave 2 packet versioning and auditability.

Goal:
Make bid packets versioned, immutable-by-issue, and auditable.

Required capabilities:
- stable packet version identifier
- revision metadata (actor, timestamp, reason)
- ability to compare revisions/deltas
- audit trail tying issued packets to recipients and downstream actions

Instructions:
- Locate current bid packet, share/export, and revision-related models/routes/components.
- Introduce the smallest coherent versioning model that can support future diffing and audit exports.
- Prefer append-only revision records over destructive overwrite.
- Add tests around version creation and retrieval where feasible.

Success criteria:
A PM can answer: what changed, who changed it, when, and which version was sent to which subcontractor.

Deliver:
- implementation
- schema/model/API/UI notes as needed
- evidence summary
```

### Gemini
```text
Act as a systems designer focused on trust, revision integrity, and downstream defensibility.

Task:
Implement or specify-in-code a packet versioning and audit system for BuildBid so bid package revisions are traceable and comparable.

Prioritize:
- immutable issued versions
- revision reason capture
- actor/timestamp traceability
- diff visibility between revisions
- support for recipient-specific audit trails

Output:
- changed files and why
- how the version model works
- what still needs follow-on work for full audit exports
```

---

## 4) Revision Diff / Traceability Prompt

### Codex
```text
You are implementing CAB Wave 2B: revision diff + traceability UX/API.

Goal:
Expose meaningful revision deltas instead of opaque packet overwrites.

Requirements:
- identify prior/current revision pair
- compute meaningful scope delta metadata
- show changed sections/items/attachments if the repo supports them
- preserve actor, timestamp, version id, and release note / reason
- avoid leaking unrelated project data in scoped views/exports

Instructions:
- Find current export/share/revision surfaces.
- Add a diff representation that is useful for PM review and subcontractor change communication.
- Keep the representation simple and auditable over fancy.
- Add tests for scoped data exposure where possible.

Deliver:
- implementation
- concise explanation of delta model
- known limitations
```

### Gemini
```text
Act as a release-readiness reviewer tasked with making revisions explainable.

Implement a revision diff and traceability layer that answers:
- what changed?
- who changed it?
- when did it change?
- which version is now authoritative?
- what delta should downstream subcontractors receive?

Bias toward:
- clear audit trails
- scoped outputs
- human-readable summaries
- minimal ambiguity in version lineage
```

---

## 5) Connector Loop Closure Prompt

### Codex
```text
You are implementing CAB Wave 3 connector loop closure for BuildBid.

Goal:
Make external connectors operationally trustworthy, not just present in the codebase.

Required outcomes:
- explicit healthy/degraded/error status for each connector
- sync event logging with root-cause visibility
- reconciliation from external action back to internal record
- retry/remediation path for failures

Instructions:
- Inventory existing connectors (QuickBooks, Outlook, Procore, others discovered in repo).
- Trace each connector from auth -> token storage -> sync/action -> status/logging -> UI visibility.
- Close the biggest loop gaps first, especially where connector status is implied but not provable.
- Add tests for core status/logging behavior where practical.

Deliver:
- implementation
- connector loop-closure checklist
- evidence of what is now queryable/visible
```

### Gemini
```text
Act as an integration reliability engineer for CAB Wave 3.

Mission:
Audit and improve connector loop closure so BuildBid can prove the state of its external integrations.

Focus on:
- health visibility
- sync logs
- degraded-state handling
- reconciliation identifiers linking external actions to internal records
- operator remediation UX or at least actionable error surfaces

Output:
- summary of connectors reviewed
- gaps closed
- remaining loop gaps that should block release promotion
```

---

## 6) QA Gates Prompt

### Codex
```text
You are implementing CAB Wave 4 QA and release gates.

Goal:
Create evidence-based go/no-go gates for security, subcontractor workflow, packet revisions, and connector loop closure.

Required outcomes:
- explicit gate checklist with blocker semantics
- automated tests mapped to gates where possible
- manual smoke checklist for remaining high-risk paths
- concise evidence artifact or doc update showing pass/fail status

Instructions:
- Build on existing tests and docs rather than creating parallel processes.
- Organize gates so CAB can review them quickly.
- Mark any unverified item as not passed; do not hide uncertainty.

Deliver:
- updated docs/tests/checklists
- gate matrix
- pass/fail evidence summary
```

### Gemini
```text
Act as the final CAB-oriented QA lead.

Task:
Define and/or implement the release gates that must pass before launch. The gates must cover:
- security and trust boundaries
- subcontractor end-to-end workflow
- packet versioning and revision traceability
- connector loop closure
- manual operator smoke checks

Output requirements:
- clear go/no-go criteria
- explicit blockers vs warnings
- evidence references
- recommended decision if the release were reviewed today
```

---

## Recommended Dispatch Order

1. Security hardening
2. Subcontractor workflow closure
3. Packet versioning + audit
4. Revision diff / traceability
5. Connector loop closure
6. QA gates / release evidence

## Dispatch Notes

- Use **Codex** for implementation-heavy, multi-file refactors or test additions.
- Use **Gemini** for review-shaped hardening, gap analysis, and release-readiness framing.
- Do not combine two waves into one prompt unless the repo state proves they are inseparable.
- Require each worker to return: changed files, evidence, unresolved blockers.
