# Interviewer Issues Register — Campaign Readiness
Date: 2026-03-05
Owner: Lenny

## Source
- `reviews/customer-interviews/2026-03-05-pass1-discovery.md`
- `reviews/customer-interviews/2026-03-04-pass2-verification.md`

## P0 Issues (must be closed before campaign go-live)

1) **Public share trust gap (token/customer flow)**
- Interview signal: Trial users + GC PM reported brittle customer handoff.
- Fix shipped in this pass:
  - Share page now resolves public tokens via `/api/share/{token}` before auth fallback.
  - Customer CSV export supports tokenized access through `shareToken` on export route.
  - Contractor view now generates and uses customer token links.
- Evidence paths:
  - `src/app/share/[id]/page.tsx`
  - `src/app/api/estimate/[id]/export/route.ts`

2) **Scope freeze + delta accountability (CUST-INT-015)**
- Interview signal: Subcontractors will not trust silent scope drift.
- Status: OPEN (implementation queued)
- Required closure: baseline snapshot + signed delta report + unresolved delta acknowledgement.

3) **Trade submission cockpit + immutable handoff receipt (CUST-INT-016)**
- Interview signal: PM needs one-screen readiness + receipt trail.
- Status: OPEN (implementation queued)
- Required closure: due-date readiness panel + checksum receipt + hard blocking for missing artifacts.

## P1 Issues (campaign-phase follow-through)

4) **Exception playbooks + SLA (CUST-INT-017)** — OPEN
5) **Executive margin bridge packet (CUST-INT-018)** — OPEN
6) **Field constructability gate (CUST-INT-019)** — OPEN
7) **Role-based trial activation rails (CUST-INT-020)** — OPEN

## Acceptance Gate for "interview items addressed"
- Every CUST-INT item must include:
  1. Code artifact
  2. Test artifact
  3. Demo proof note
  4. Backlog status update (DONE/PARTIAL/OPEN)

Until (2) and (3) exist for P0 items, claim remains PARTIAL.
