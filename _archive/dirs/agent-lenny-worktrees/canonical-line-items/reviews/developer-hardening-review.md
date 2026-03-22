# BuildBid Developer Hardening & Speed Review

Date: 2026-03-01
Repo: `/Users/harrisonfethe/.openclaw/workspace/construction-bid-app`

## Executive Summary
- Fixed `/dashboard/projects` 404 by implementing a real page at `src/app/dashboard/projects/page.tsx` and linking it from dashboard.
- Verified current internal `href` usage resolves to existing routes, with one notable UX gap: landing footer uses `href="#"` placeholders for Privacy/Terms/Support (not real pages).
- 3D/vision accuracy issues are primarily caused by prompt-only geometry extraction, no calibration, and unsafe JSON-repair parsing.
- Security posture is mixed: good baseline auth + RLS exists, but multiple sensitive API routes are unauthenticated and one RLS policy leaks shared estimates too broadly.
- Performance is acceptable for most routes, but heavy client bundles and middleware scope are avoidable bottlenecks.

---

## 1) 404 Bug + Navigation Link Verification

## ✅ Fix implemented
Created route:
- `src/app/dashboard/projects/page.tsx`

Behavior:
- Requires auth (redirects unauthenticated users to `/login?redirectTo=/dashboard/projects`).
- Lists current user estimates from Supabase (`id`, `project_name`, `status`, `created_at`, `updated_at`).
- Provides “Open” deep link to `/estimate/[id]` and CTA to `/upload`.

Also updated:
- `src/app/dashboard/page.tsx`
  - Added “My Projects” card linking to `/dashboard/projects`.

## Link audit results
- Internal app links (`/dashboard`, `/upload`, `/billing`, `/login`, `/quote`, `/demo-enterprise`, dynamic estimate/share links) resolve to existing routes.
- **Issue found:** landing footer has placeholder links:
  - `src/app/page.tsx` → `href="#"` for Privacy, Terms, Support.
  - These are not broken routes, but they are non-functional nav items and should be replaced with real pages or removed.

---

## 2) Test Coverage Gap + Playwright Plan (Buttons/Links/Forms)

Current state:
- 29 test files exist (unit/integration/e2e), but no full UI interaction matrix across all buttons/links/forms.

## Proposed Playwright structure

Create under `tests/e2e/ui/`:

```text
tests/e2e/ui/
  00-route-link-integrity.spec.ts
  01-public-nav-and-cta.spec.ts
  02-auth-flow.spec.ts
  03-dashboard-projects.spec.ts
  04-upload-form-validation.spec.ts
  05-upload-success-flow.spec.ts
  06-estimate-editor-actions.spec.ts
  07-estimate-share-export.spec.ts
  08-billing-checkout.spec.ts
  09-voice-estimate-panel.spec.ts
  10-vision-3d-tools.spec.ts
  11-demo-pages-controls.spec.ts
  12-error-empty-states.spec.ts
```

## Coverage intent by file
- **00-route-link-integrity**: crawl all `<a>` + Next `Link` targets discovered from rendered nav/pages; assert non-`#` links return 2xx/3xx and page heading renders.
- **01-public-nav-and-cta**: home/nav/footer all clickable controls; ensure CTA destinations load.
- **02-auth-flow**: login happy path, invalid creds, redirect handling, protected-route redirects.
- **03-dashboard-projects**: table rendering, empty state, open estimate action, new estimate CTA.
- **04/05-upload**: all form controls (file picker, submit, validation, size/type errors), successful submit path.
- **06-estimate-editor-actions**: every toolbar/button in `/estimate/[id]` (save, edits, chat/panel toggles, line-item mutations).
- **07-share-export**: share token creation, open shared URL, export/proposal actions.
- **08-billing**: pack selection buttons, checkout request success/failure handling.
- **09-voice-estimate-panel**: start/stop mic controls (mock), submit transcript, result routing.
- **10-vision-3d-tools**: image upload/action buttons in 3D/vision pages; API stubbed assertions for state transitions.
- **11-demo-pages-controls**: every button/link in demo pages (`/demo`, `/demo-enterprise`, `/demo-3d`).
- **12-error-empty-states**: no data, auth expired, API 4xx/5xx UI handling.

Implementation notes:
- Use `data-testid` on non-semantic buttons for deterministic selectors.
- Add helper that fails test if any visible button/link is untested on the page (interaction inventory snapshot).
- Run in CI with authenticated storage state for protected-area suites.

---

## 3) 3D Pipeline Review (Why models are inaccurate)

Reviewed files:
- `src/app/api/3d/*`
- `src/app/api/vision/*`

## Primary root causes
1. **No scale calibration or camera metadata grounding**
   - Endpoints rely on `scaleHint || 1` and visual guesses; no lens/depth/reference-object calibration.
2. **Prompt-only geometry inference**
   - `vision/image-to-3d`, `vision/site-to-3d`, `vision/floorplan` depend on LLM extraction without deterministic CV/geometric post-processing.
3. **Aggressive JSON “repair” patterns hide model failure**
   - Multiple routes auto-close braces/brackets and parse partial output; this can transform invalid/incomplete responses into plausible but wrong geometry.
4. **Bounding-box volume approximation is too coarse**
   - `api/3d/image-to-model` derives concrete/material quantities from bbox volume, which overestimates irregular geometries.
5. **Inconsistent model/provider APIs and params**
   - Mixed Tripo/fal/Gemini/Anthropic flows with inconsistent prompt structures and defaults causes non-repeatable outputs.

## Recommended fixes (priority order)
1. Add explicit calibration stage:
   - Require known reference (scale marker, known object, or plan scale text extraction).
   - Reject/flag outputs when scale confidence is low.
2. Replace bbox-only quantitying with mesh-based or segmented volume estimation:
   - voxel/mesh integration, planar area extraction, and element-class-specific formulas.
3. Stop silent JSON auto-repair for production paths:
   - enforce schema validation (`zod`), fail fast with retriable error.
4. Introduce confidence gating:
   - if confidence < threshold, route to HITL verify instead of returning “final” quantities.
5. Standardize one provider pipeline per task class + version pinning:
   - keep deterministic prompts, controlled hyperparameters, and regression fixtures.

---

## 4) Performance Findings

## Build/runtime signals
From `npm run build`:
- Largest page bundle: `/estimate/[id]` at **457 kB first-load JS**.
- `/vision` also heavy at **379 kB first-load JS**.
- Middleware bundle: **85.7 kB**.

Quick local response checks (`next start`):
- `/` ~68ms
- `/api/health` ~13ms
- `/api/estimates` (unauth) ~6ms

## Bottlenecks / improvements
1. **Heavy estimate page client bundle**
   - Split rarely used panels/components with dynamic imports (agent panel, advanced 3D blocks).
2. **Middleware runs on broad matcher**
   - Current matcher includes most routes; reduce scope to protected pages to lower per-request overhead.
3. **Synchronous long-poll APIs**
   - 3D routes poll inside request loop up to 90s/120s; move to async job queue + status endpoint.
4. **Possible over-fetch/duplicate transforms in estimate UI**
   - centralize derived totals memoization and avoid repeated large object cloning in state updates.

---

## 5) Security Review (middleware, auth callback, RLS, route protection)

## Strengths
- Middleware redirects unauthenticated users from key protected pages.
- Auth callback exchanges code and upserts profile.
- Core RLS exists for `profiles` and `estimates`.

## Critical issues
1. **Overly broad shared-estimate policy**
   - `supabase/migrations/002_share_tokens.sql` policy:
     - `USING (share_token IS NOT NULL)`
   - This allows selecting **all** rows that have any token, not just token-matched rows in query context. Tighten policy to token-constrained access pattern (via security-definer RPC or strict predicate design).

2. **Unauthenticated direct estimate API**
   - `src/app/api/estimate/[id]/route.ts` has no auth/ownership check for GET/POST.
   - Potential IDOR: anyone with estimate ID can read/overwrite via this route path.

3. **3D scene endpoint uses admin client without user check**
   - `src/app/api/3d/scene/route.ts` queries via `adminDb` and accepts arbitrary `estimateId`.
   - Bypasses RLS and exposes estimate data if IDs are guessed.

## High-priority hardening actions
- Enforce auth + ownership checks on:
  - `/api/estimate/[id]`
  - `/api/3d/scene`
  - any endpoint that reads/writes estimate/project records.
- Remove service-role access from user-facing read paths unless absolutely required.
- Narrow middleware matcher and add explicit API auth guards where needed.

---

## 6) Code Quality Findings

1. **Duplicated connector logic**
   - `src/lib/connectors/procore.ts` and `src/lib/agent/connectors/procore.ts` are duplicate (file-level diff reports identical).
   - Consolidate into one module.

2. **Type safety gaps (`any` usage in critical API routes)**
   - Several AI/3D endpoints rely on `any` and manual JSON parsing.
   - Add typed schemas and parse guards.

3. **Missing defensive handling for third-party API variability**
   - Many routes assume response shape; should validate before deep property access.

4. **Non-functional nav placeholders**
   - Footer `#` links degrade UX and testability.

5. **Unused computed expression**
   - `src/app/api/3d/quantities/route.ts` has a no-op sum expression (`costs.concrete.total + ...`) with no assignment.

---

## 7) “World Model” Tab Search

- Codebase search for `World Model`, `world model`, `world-model`, `world_model` found only:
  - `REVIEW-BACKLOG.md` checklist mention.
- No actual app route/tab/component found in source.
- Live homepage navigation snapshot also shows no “World Model” tab.

**Result:** nothing active to remove right now; keep a regression check to prevent accidental reintroduction.

---

## Recommended Next Sprint (ordered)
1. Lock down `/api/estimate/[id]` and `/api/3d/scene` ownership/auth immediately.
2. Fix share-token RLS policy to token-bound access.
3. Add Playwright UI matrix suite (structure above) with required `data-testid`s.
4. Introduce schema validation + confidence gating in all vision/3D endpoints.
5. Split heavy bundles on `/estimate/[id]` and `/vision`; move long 3D generation to async jobs.
