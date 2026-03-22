# True Customer Interview Loop — Pass 2 Verification
Date: 2026-03-06
Owner: Lenny

## Environment & Inputs
- Edrive check: `/Volumes/Edrive` **exists**
- Reviewed artifacts:
  - `reviews/customer-interviews/2026-03-05-pass2-verification.md`
  - `reviews/customer-interviews/2026-03-06-pass1-discovery.md`
  - `BACKLOG.md`
  - `git log --oneline -40`
- Verification test run (current branch):
  - `tests/api/itb-routes.test.ts`
  - `tests/api/estimate-approval-route.test.ts`
  - `tests/security/estimate-ledger-immutability.test.ts`
  - `tests/api/share-allowed-view-enforcement.test.ts`
  - Result: **7/7 passed**

## Quick re-run of 6 interview perspectives (current behavior)
1. **Subcontractor bidder:** ITB invite/submit exists, but no clear drawing download + no visible confirmation/amendment UX. **Pain persists.**
2. **GC PM:** ITB comparison page exists but still MVP-level; no full scope-normalized leveling cockpit. **Pain persists.**
3. **Estimator/Precon:** governance + validation primitives exist, but no low-confidence resolution queue. **Pain persists.**
4. **CFO/Executive:** margin math exists in share view, but no target-margin controls/alerts and no executive packet flow. **Pain persists.**
5. **Field superintendent:** no constructability rule gate path/evidence. **Pain persists.**
6. **Trial user:** onboarding sample exists, but weak post-onboarding activation path and reliability still needs hard proof at 99%+ upload target. **Pain persists.**

## Open CUST-INT item verification matrix

| Item | Status | Verification evidence |
|---|---|---|
| CUST-INT-015 Scope freeze + delta accountability | PARTIAL | `src/lib/estimate-governance.ts`; `tests/security/estimate-ledger-immutability.test.ts`; `tests/api/estimate-approval-route.test.ts` |
| CUST-INT-016 Trade submission cockpit + immutable handoff receipt | PARTIAL | `e6fe863`; `src/app/itb/[token]/page.tsx`; `src/app/dashboard/itb-comparison/page.tsx`; `tests/api/itb-routes.test.ts` |
| CUST-INT-017 Exception playbooks + SLA | NOT STARTED | No route/page/test/commit evidence in current scan |
| CUST-INT-018 Executive margin bridge packet | NOT STARTED | No route/page/test/commit evidence in current scan |
| CUST-INT-019 Field constructability gate | NOT STARTED | No route/page/test/commit evidence in current scan |
| CUST-INT-020 Role-based trial activation rails | NOT STARTED | No route/page/test/commit evidence in current scan |
| CUST-INT-021 Drawing access from ITB invite links | NOT STARTED | `src/app/itb/[token]/page.tsx` present, but no verified drawing download path in scan |
| CUST-INT-022 Bid submission confirmation + amendment flow | PARTIAL | ITB submit route/tests present (`tests/api/itb-routes.test.ts`), but no amendment/version UX evidence |
| CUST-INT-023 Bid leveling workspace (scope-normalized comparison) | PARTIAL | `src/app/dashboard/itb-comparison/page.tsx` exists, but normalization/exclusions/qualification depth not evidenced |
| CUST-INT-024 Low-confidence item resolution queue | NOT STARTED | No dedicated queue route/page/test found |
| CUST-INT-025 Cost provenance / audit trail per line item | PARTIAL | `src/app/share/[id]/page.tsx` includes `source` field in line item type, but no full provenance trail/export proof |
| CUST-INT-026 Real-time margin control layer | PARTIAL | Margin/markup controls in `src/app/share/[id]/page.tsx`; missing target-margin guardrails/alerts |
| CUST-INT-027 Post-onboarding activation flow | NOT STARTED | `src/lib/onboarding.ts` handles seed sample only; no post-delete activation wizard flow |
| CUST-INT-028 Upload reliability hardening to 99%+ | PARTIAL | Fix/test commits: `0cd7302`, `09f2689`, `5090997`, `b1d6a90`; no 100/100 cross-browser proof artifact in this pass |
| CUST-INT-029 Constructability rules engine | NOT STARTED | No constructability rule engine route/test evidence in current scan |
| CUST-INT-030 Pricing page + plan tiers | NOT STARTED | No `src/app/pricing` route found |
| CUST-INT-QB-001 QuickBooks integration | NOT STARTED | No QuickBooks/QBO implementation evidence in `src/app`, `src/lib`, `tests` scan |
| CUST-INT-PM-001 Project planning & tracking | PARTIAL | `src/app/dashboard/projects` exists, but no milestone/timeline/Gantt evidence for requested scope |
| CUST-INT-EAC-001 Estimate vs actual cost tracking | NOT STARTED | No estimate-vs-actual workflow evidence in current scan |
| CUST-INT-REG-001 Public token share export path | UNVERIFIED (REOPEN) | `src/app/share/[id]/page.tsx` export uses `/api/estimate/${id}/export?...&shareToken=...`; `requireEstimateAccess` expects estimate `id` match with share token in `src/lib/auth-utils.ts` |
| CUST-INT-REG-002 Approval-gated export loop friction | PARTIAL (OPEN) | `src/app/api/estimate/[id]/export/route.ts` blocks export when not approved (403) |

## DONE-claim audit
- No open CUST-INT item had sufficient new evidence to move to DONE in this pass.
- Any implied completion without test/path/commit proof remains open.

## Regression scan (new)

### CUST-INT-REG-003 (P1)
**World model discoverability regression after nav simplification.**
- Evidence: commit `6326ffc` — `fix(nav): remove World Model link from top navigation`
- Risk: users may not discover one of the most differentiating features (`/world`) during trial/product walkthrough.

## DID / NEXT / NEED

### DID
- Re-ran customer interview verification pass against latest code + commit history.
- Verified core ITB/governance/share tests still green (**7/7**).
- Reclassified open CUST-INT items with evidence-backed statuses.
- Identified one new regression (`CUST-INT-REG-003`).

### NEXT
1. Close `CUST-INT-REG-001` by resolving share-token export path mismatch and adding e2e coverage.
2. Build `CUST-INT-021/022/023` as one GTM-critical vertical slice (drawings + receipt/amend + normalized leveling).
3. Ship post-onboarding activation rails (`CUST-INT-027`) and pricing page (`CUST-INT-030`) for conversion.

### NEED
- Product decision: keep strict approval gating on export (`CUST-INT-REG-002`) or allow controlled pre-approval customer export.
- Owner assignment for QB + estimate-vs-actual execution track.

## Top 3 objectives for next sprint
1. **P0:** Sub bid flow completion (`CUST-INT-021/022/023`) end-to-end with evidence.
2. **P0:** Share/export trust fixes (`CUST-INT-REG-001`) + regression tests.
3. **P1:** Conversion rails (`CUST-INT-027`, `CUST-INT-030`) and onboarding-to-value instrumentation.
