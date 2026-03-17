# BuildBid UX & Product Design Review
**Date:** 2026-03-17  
**Reviewer:** Senior Product Designer & UX Researcher (Construction Tech)  
**Target Audience:** General Contractors & Estimators  

## VERDICT: 🛑 BLOCK

BuildBid cannot be released to general contractors in its current state. The core estimating loop—the most heavily used feature by our power users—is fundamentally broken for keyboard-first navigation. Furthermore, the field experience on mobile remains unusable. 

Because no UX changes were merged since the previous Day 3 review (2026-03-11), the blocking issues remain active.

---

## Scorecard

| Category | Score (1-5) | Status | Justification |
| :--- | :---: | :--- | :--- |
| **1. Estimate Creation Flow** | **1.0** | 🛑 CRITICAL | Zero keyboard tab-targeting on editable spans. Breaks estimator workflow. |
| **2. Error States** | **4.8** | ✅ PASS | Excellent, specific, actionable, and inline (carried over from previous review). |
| **3. 3D Lot Viewer** | **3.5** | ⚠️ CONCERNS | Intuitive baseline, but lacks onboarding hints for non-technical users. |
| **4. Mobile Responsiveness** | **1.5** | 🛑 CRITICAL | Tables force horizontal scroll (`overflow-x-auto`); lacks responsive card layout. |
| **5. Industry Terminology** | **4.0** | ✅ PASS | GC language is solid (Trade Packages, Lots, Line Items). |
| **6. Trade Partitioning** | **4.5** | ✅ PASS | Bid package splits are clear and responsive for subcontractors. |
| **7. Accessibility (a11y)** | **1.0** | 🛑 CRITICAL | Hard fail. Interactive elements lack `tabIndex`, `role="button"`, and ARIA. |

**Overall:** **2.9 / 5** — 3 critical scores < 2.0

---

## 🛑 Critical Findings (Blocking)

### 1. Keyboard Navigation is Broken in the Core Estimating Loop
- **Location:** `src/components/editable-line-item.tsx`
- **Issue:** The `renderCell` function relies on a simple `<span>` with an `onClick` handler. It completely lacks `tabIndex={0}`, `role="button"`, and an `onKeyDown` handler to listen for `Enter` or `Space`. The existing `handleKeyDown` function only fires *after* the input is active — too late in the interaction model.
- **Impact:** Estimators are power users who "live on the keyboard" (often 10-key). Forcing mouse interaction for every line item activation = immediate product rejection.
- **Fix:** Add `tabIndex={0}`, `role="button"`, and `onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') startEdit(field); }}` to the span in `renderCell`.

### 2. Mobile Field Experience is Unusable
- **Location:** `src/app/estimate/[id]/page.tsx` (Lines 781 and 875)
- **Issue:** Main data tables wrapped in `overflow-x-auto` divs. No mobile card layout for viewports < 768px.
- **Impact:** Superintendents/PMs on iPad or iPhone cannot adjust quantities or costs on-site without constant horizontal scrolling with lost row/column context.
- **Fix:** Implement a `<768px` card layout for line items OR add a banner: "For best experience, use desktop or tablet in landscape mode."

---

## ⚠️ Non-Blocking Concerns

### 1. 3D Viewer Lacks GC-Friendly Onboarding
- **Location:** `src/components/site-3d-viewer.tsx`
- **Issue:** Standard `OrbitControls` — intuitive for 3D-savvy users, but non-technical GCs unfamiliar with middle-click-to-pan/scroll-to-zoom will be confused.
- **Recommendation:** Add a small overlay: "Left Click: Rotate | Scroll: Zoom | Right Click: Pan"

### 2. 3D Canvas Lacks ARIA Context
- **Location:** `src/components/site-3d-viewer.tsx`
- **Issue:** `<Canvas>` has no ARIA descriptive labels or keyboard alternatives.

### 3. Undo Button Placement
- **Location:** `src/app/estimate/[id]/page.tsx`
- **Issue:** Undo is in the top header — far from edit action on long estimates. A floating/sticky toast undo would be more ergonomic.

---

## 📈 What Improved Since Last Review (2026-03-11)
- **Nothing UX-related.** Single commit since March 11 was a backend security fix.

## 📉 What Regressed or Stalled
- **Stalled (6 days):** `EditableLineItem` keyboard/accessibility fixes not implemented.
- **Stalled (6 days):** Mobile responsive card layout for estimate tables not implemented.
- UX engineering queue appears fully blocked or deprioritized.

---

## Release Readiness Call

**DO NOT DEPLOY.**

Engineering must immediately prioritize:
1. `tabIndex={0}` + `role="button"` + `onKeyDown` on all editable spans in `editable-line-item.tsx`
2. Mobile card layout (or viewport warning) for estimate page tables

These are 2-4 hour fixes that unblock release.
