# True Customer Interview Loop — Pass 2 Verification
Date: 2026-03-05
Owner: Lenny

## Scope & Evidence Inputs
- `reviews/customer-interviews/2026-03-05-interviewer-issues-register.md`
- `BACKLOG.md` (customer-interview items were missing; see backlog update section below)
- Recent commits reviewed (`git log --oneline -40`), including:
  - `e6fe863` feat: trade-scoped ITB invite submission + comparison MVP
  - `12c337e` test(backlog): pass-2 verification evidence and e2e selector/redirect fixes
  - `06ca277` docs(backlog): pass 2 regression updates

## 6 Specialized Interview Perspectives (quick rerun)

1. **GC PM / bid coordinator perspective**
- Signal: Needs single-screen submission readiness and immutable receipt trail.
- Current state: partial scaffolding exists (`/dashboard/itb-comparison`, approval + change ledger APIs), but no unified cockpit for due-date readiness + artifact completeness + receipt checksum.
- Verdict: **Still painful**.

2. **Estimator / scope owner perspective**
- Signal: Needs strict scope freeze and visible delta accountability before handoff.
- Current state: immutable change events + approval guard are present (`tests/security/estimate-ledger-immutability.test.ts`, `tests/api/estimate-approval-route.test.ts` pass), but no explicit baseline freeze UX + unresolved-delta acknowledgment gate.
- Verdict: **Improved but incomplete**.

3. **Subcontractor bidder perspective**
- Signal: Needs clean trade-scoped scope and frictionless submit flow.
- Current state: ITB invite + submit route and trade-scoped page exist (`src/app/itb/[token]/page.tsx`, `tests/api/itb-routes.test.ts` pass).
- Verdict: **Meaningfully improved**.

4. **Executive/CFO margin-control perspective**
- Signal: Needs margin-bridge packet with rationale, deltas, exclusions.
- Current state: no dedicated executive packet generation flow found.
- Verdict: **Still missing**.

5. **Field operations / constructability perspective**
- Signal: Needs constructability gate before bid release.
- Current state: no explicit field constructability gate route/page/test found in current evidence set.
- Verdict: **Missing**.

6. **Trial activation / onboarding perspective**
- Signal: Needs role-based activation rails for pilot users.
- Current state: no explicit trial-role activation workflow/evidence tied to interview items.
- Verdict: **Missing**.

## CUST-INT Open Item Verification Matrix

| Item | Status | Evidence | Notes |
|---|---|---|---|
| CUST-INT-015 Scope freeze + delta accountability | PARTIAL | `src/lib/estimate-governance.ts`; `tests/security/estimate-ledger-immutability.test.ts` (2/2 pass); `tests/api/estimate-approval-route.test.ts` (1/1 pass) | Core primitives exist (approval + immutable ledger), but no explicit “scope freeze baseline + unresolved delta acknowledgment” product flow found. |
| CUST-INT-016 Trade submission cockpit + immutable handoff receipt | PARTIAL | `e6fe863`; `src/app/itb/[token]/page.tsx`; `src/app/dashboard/itb-comparison/page.tsx`; `tests/api/itb-routes.test.ts` (2/2 pass) | Trade-scoped ITB + comparison shipped, but no one-screen readiness cockpit + receipt checksum/proof chain. |
| CUST-INT-017 Exception playbooks + SLA | NOT STARTED | No route/page/test or commit evidence mapped to this item in reviewed artifacts | Reopen/keep open. |
| CUST-INT-018 Executive margin bridge packet | NOT STARTED | No route/page/test or commit evidence mapped | Reopen/keep open. |
| CUST-INT-019 Field constructability gate | NOT STARTED | No route/page/test or commit evidence mapped | Reopen/keep open. |
| CUST-INT-020 Role-based trial activation rails | NOT STARTED | No route/page/test or commit evidence mapped | Reopen/keep open. |

### DONE Claims Audit
- No CUST-INT-* items were marked DONE in `BACKLOG.md`, so no DONE→UNVERIFIED reopen action was required.
- However, customer-interview tracking itself was absent from `BACKLOG.md`; added in this pass.

## Regression Scan (new pains introduced)

### CUST-INT-REG-001 (P0)
**Public share customer CSV export path likely broken for tokenized public links.**
- Why: share page uses `/api/estimate/${id}/export?view=customer&shareToken=${shareToken}` where `id` can be the share token on public links (`/share/[token]`), but export route auth helper expects estimate ID for DB lookup (`requireEstimateAccess`).
- Evidence:
  - `src/app/share/[id]/page.tsx` (public token flow and export URL construction)
  - `src/lib/auth-utils.ts` (`requireEstimateAccess` queries `.eq("id", estimateId).eq("share_token", shareToken)`)
  - `src/app/api/estimate/[id]/export/route.ts` uses `requireEstimateAccess(id, shareToken, requestedView)`
- Impact: direct customer download from public token link may fail, reintroducing “brittle handoff” pain.

### CUST-INT-REG-002 (P1)
**Export hard-gated on approval may block early customer communication loops.**
- Why: export route returns 403 unless estimate approved.
- Evidence: `src/app/api/estimate/[id]/export/route.ts` (`isEstimateApproved` check).
- Impact: can delay customer-facing estimate iteration if teams rely on CSV during pre-approval negotiation.
- Note: may be intentional governance; needs explicit product decision + UX messaging.

## DID / NEXT / NEED

### DID
- Re-verified customer interview register against current code + tests + commits.
- Ran targeted regression tests:
  - `tests/api/itb-routes.test.ts`
  - `tests/api/estimate-approval-route.test.ts`
  - `tests/security/estimate-ledger-immutability.test.ts`
  - `tests/api/share-allowed-view-enforcement.test.ts`
  - Result: **7/7 tests passing**.
- Added CUST-INT and CUST-INT-REG items with priorities into `BACKLOG.md`.

### NEXT
1. Implement estimate-token resolution in export route for public share links (close CUST-INT-REG-001).
2. Build explicit scope-freeze baseline + unresolved delta acknowledgment UX (advance CUST-INT-015 to DONE).
3. Ship first version of trade submission readiness cockpit + immutable receipt checksum (advance CUST-INT-016).

### NEED
- Product decision on whether pre-approval customer CSV export should be allowed (CUST-INT-REG-002).
- UI/UX acceptance criteria for cockpit + receipt artifact format.

## Top 3 Objectives for Next Sprint
1. **P0:** Fix tokenized public export regression and add e2e for `/share/[token]` → customer CSV download.
2. **P0:** Deliver scope-freeze baseline and delta acknowledgment gate with audit evidence.
3. **P1:** Deliver trade submission cockpit v1 (readiness checklist, due dates, immutable handoff receipt checksum).
