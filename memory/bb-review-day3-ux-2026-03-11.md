# BB-REVIEW Day 3 — UX/Design & Contractor Usability
**Reviewer:** Senior Product Designer / UX Researcher  
**Date:** 2026-03-11  
**Repo Reviewed:** `/Volumes/Edrive/Projects/bidcraft`  
*(Note: No Day 2 review file was found in memory; skipping context integration from Day 2).*

## Verdict
**BLOCK** (Release blocked due to broken keyboard navigation for power users and unoptimized mobile editing path).

---

## Scorecard
| Category | Score (1-5) | Assessment |
|---|---:|---|
| Estimator workflow efficiency | 2.0 | Mouse-heavy. Lack of keyboard tabbing in the primary table breaks standard estimator workflow. |
| Error states & validation | 4.8 | Excellent. Validation provides specific codes, suggestions, and engineering notes inline. |
| 3D Lot Viewer / Visuals | 4.5 | Highly intuitive. Uses clear visual envelopes (Ranch, Two-Story) and automatic site-cost allocation. |
| Mobile Responsiveness | 2.5 | Passes for tablet viewing, but the horizontal-scrolling table makes line-item editing on a phone unusable. |
| Industry Terminology | 4.5 | Strong use of GC terms (GC Scope, Distribute Margin, Overhead/Profit, CSI Divisions, NIC). |
| Trade Partitioning | 4.5 | Bid packages are clear, CSI-aligned, flag self-perform vs. sub, and have direct "Invite Subs" actions. |
| Accessibility | 1.5 | Severe failure on keyboard navigation for interactive elements. |

**Overall:** **3.4 / 5** (Averages out okay, but critical blockers exist in core paths).

---

## Critical Findings (Blocking Release)

### 1) Broken Keyboard Navigation in Primary Estimate Table
- **Location:** `src/components/editable-line-item.tsx`
- **Issue:** The inline editing cells are implemented as `<span>` tags with `onClick` handlers, lacking `tabIndex` or `role="button"`. 
- **Impact:** Experienced estimators expect spreadsheet-like keyboard navigation (tabbing through quantity and cost fields). Forcing a mouse click to activate every single field edit completely ruins workflow efficiency and violates basic accessibility standards.

### 2) Mobile Line-Item Editing is Unusable
- **Location:** `src/app/estimate/[id]/page.tsx`
- **Issue:** The main line-item table is wrapped in `<div className="overflow-x-auto">`. There is no responsive card-based layout for mobile view.
- **Impact:** Foremen or PMs trying to adjust quantities or unit costs on-site using a phone will have to horizontally scroll a wide table and tap tiny inline spans to open inputs. This breaks the mobile key path for estimate adjustment.

---

## Non-Blocking Concerns

### 1) Missing ARIA Attributes on Toggles
- **Location:** `src/app/estimate/[id]/page.tsx`
- **Issue:** Expandable sections (like the Review Council toggle) lack `aria-expanded` and `aria-controls` attributes, hindering screen readers.

### 2) Undo Button Placement
- **Location:** `src/app/estimate/[id]/page.tsx`
- **Issue:** The Undo button appears in the top header next to "Save Changes". For a long estimate table, placing this far away from the actual edit action requires excessive scrolling. A floating or sticky toast for undo would be more ergonomic.

### 3) Dense "Validation Dashboard" on Small Screens
- **Location:** `src/components/validation-dashboard.tsx`
- **Issue:** The 6-column grid (`md:grid-cols-4 lg:grid-cols-6`) for stats will stack into 2 columns on mobile, pushing the actual actionable errors far down the page.

---

## The Good (Highlights)

- **Lot Drilldown (`src/components/lot-drilldown.tsx`):** Brilliant UX for non-technical users. Automatically splitting site-wide costs proportionally while allowing simple emoji-based envelope selection (e.g., 🏡 Ranch vs 🏛️ Colonial) is exactly how developers think.
- **Trade Packages (`src/components/trade-packages-view.tsx`):** The stacked cost distribution bar and clear demarcation of "Self-perform" vs "Subcontractor" packages is very well executed.
- **Error States (`src/components/editable-line-item.tsx`):** The expandable validation badge that shows the exact error, a suggested fix, and an engineering note is a best-in-class implementation for complex data entry.

---

## Release Readiness Call
**Recommended status:** **BLOCK**. Do not release to estimators until the `EditableLineItem` component supports keyboard tabbing and a mobile-friendly view (or at least a warning that editing requires a desktop/tablet) is implemented.