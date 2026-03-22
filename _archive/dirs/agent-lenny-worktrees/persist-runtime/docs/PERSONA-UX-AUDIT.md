# BuildBid UX Audit — Synthetic Persona Interviews
**Date:** 2026-03-07
**Method:** 5 synthetic construction personas walk through the full app flow

---

## Persona 1: "Big Mike" Kowalski — GC Owner, 55, 30 years experience
**Company:** Kowalski Construction (15-person GC, $8M/yr, civil + sitework)
**Tech comfort:** Uses iPad on-site, email, basic Excel. No software beyond email.

### Walk-through: Upload → Dashboard → Estimate

**🔴 CRITICAL — Upload Page:**
- "Upload Project Documents" — I don't have 'documents', I have plans. Call them **plans**, **drawings**, or **blueprints**."
- No way to name my project before uploading. I want to type "Creek Park Phase 3" BEFORE I drop files. Otherwise I'll have 20 estimates called "Untitled" and can't find anything.
- "Generate Professional Estimate" button — sounds like it's generating a proposal, not an estimate. Just say **"Analyze Plans"** or **"Start Estimate"**.
- Where's my progress? If I upload a 70MB plan set, I need to see page-by-page progress, not just a spinner.

**🔴 CRITICAL — Dashboard:**
- Project names are AI-generated garbage. "Doc 1: Two-story residential exterior — south and west..." — that's not a project name, that's the AI describing what it saw. I need to NAME my projects.
- No total dollar amount shown on the dashboard. I should see the project, the total bid amount, and the date. That's it.
- Can't search or filter projects. When I have 50 projects, how do I find "Creek Park"?
- No way to duplicate/clone an estimate (for alternates or rebid scenarios).

**🟡 MEDIUM — Estimate Page:**
- Tabs are fine but "👷 Contractor" vs "🤝 Customer" toggle doesn't make sense to me. What's the difference? I AM the contractor.
- 153 items "left to verify" — I don't want to click through 153 items one by one. Let me verify BY CATEGORY or "approve all in Earthwork".
- Where's my markup? I see 20% default but where do I change it per trade? Concrete markup is 15%, sitework is 25%.
- No per-trade subtotals visible on the main table. I need to see "Earthwork: $234,000 | Concrete: $89,000" at a glance.
- Unit costs — some are $0.00. If the AI couldn't price it, don't show $0. Show "NEEDS PRICING" in red.

**🟢 LOW — Nice to have:**
- Print-friendly view. I need to print this and hand it to my foreman.
- Bid day comparison — upload a competitor's bid sheet and see where I'm high/low.

---

## Persona 2: Sarah Chen — Senior Estimator, 38, 12 years experience
**Company:** Regional commercial GC ($50M/yr), manages 3 junior estimators
**Tech comfort:** Expert in PlanSwift, Excel, Bluebeam. Tries every new tool.

### Walk-through

**🔴 CRITICAL:**
- I need to enter a **project name**, **bid date**, **owner/client**, and **project address** before anything else. Every estimate has this metadata. Without it, this is just a quantity dump.
- The estimate table needs sortable columns. I sort by trade, by cost, by confidence — can't do any of that.
- Can't add line items manually. I see the AI extracted 153 items, but it missed the temporary shoring I know this project needs. Where's "Add Line Item"?
  - *(Note: there IS an add line item form but it's hidden — need to make it more discoverable)*
- No way to import my PlanSwift takeoffs INTO this estimate to compare AI vs manual quantities. The import API exists but there's no UI button.
- Export to Excel needs column headers that match what PlanSwift expects. Our workflow: AI estimate in BuildBid → refine in PlanSwift → final numbers back into BuildBid.
- Where are my alternates? Every bid has a base bid + 2-3 alternates. I need alternate line item groups.

**🟡 MEDIUM:**
- Confidence scores are nice but I need to see WHY. "85% confidence" — based on what? Show me the source (which sheet, which area of the plan).
- The $0.00 unit costs are embarrassing if a client sees this. Pre-fill with RSMeans or BLS data, even if approximate.
- Need a "compare to last bid" feature. I bid the same school district every year — show me how my costs shifted.

---

## Persona 3: Danny Reeves — Plumbing Sub-Contractor, 42
**Company:** Reeves Plumbing (4-person crew), bids on mechanical/plumbing scope
**Tech comfort:** Phone + paper takeoffs. Wife does the books in QuickBooks.

### Walk-through

**🔴 CRITICAL:**
- I only care about MY TRADE. Show me a filter: "Plumbing only" — hide everything else. I don't bid concrete.
- ITB (Invitation to Bid) — the `/itb/[token]` page exists but how does a GC invite me? Where does the GC create the invitation? This flow seems broken/incomplete.
- I need to submit my bid as a sub. Where's the sub bid submission form? Just: scope, my price, inclusions, exclusions, notes.
- Where does my price go into QuickBooks? My wife needs the estimate → QuickBooks invoice flow.

**🟡 MEDIUM:**
- The dark theme is hard to read on my phone in bright sunlight on the jobsite. Need a light mode option.
- I want to take a photo of my handwritten takeoff and have the AI read it. The upload page accepts images but does it handle handwritten notes?

---

## Persona 4: Maria Gonzalez — Project Manager, 35, owns 3 active projects
**Company:** Mid-size GC, manages $15M in active work
**Tech comfort:** Procore daily, Excel, some PlanSwift

### Walk-through

**🔴 CRITICAL:**
- Dashboard needs PROJECT STATUS beyond just "review/finalized". I need: Bidding → Submitted → Won → Lost → Active → Complete.
- No bid due date anywhere. Every project has a deadline. Where do I track it?
- Can't see all my estimates for ONE project. A project might have a base bid + 3 alternates + a VE (value engineering) option. I need project-level grouping.
- The "Sub-Contractors" tab says "Coming soon" — this is the #1 thing I need. GC workflow is: upload plans → get estimate → create trade packages → invite subs → compare sub bids → build final bid. The sub management is the core workflow, not an afterthought.
- Where's the change order workflow? After we win, every project has 10-30 change orders. This should be a natural extension of the estimate.

**🟡 MEDIUM:**
- Procore integration — I need my estimate to sync to Procore as a budget. The connector exists in the code but there's no UI to connect my Procore account.
- Need a "share with team" feature. My estimator starts it, I review it, the VP approves it. Role-based access.

---

## Persona 5: Jake Turner — Junior Estimator, 26, 2 years experience
**Company:** Large ENR Top 100 GC
**Tech comfort:** Digital native, uses every tool, wants AI to do the heavy lifting

### Walk-through

**🟡 MEDIUM:**
- The AI chat panel is cool but it's hidden. I didn't know I could type "reduce concrete by 10%" until I stumbled on it. Make it front and center.
- 3D Viewer is fun but useless for real estimating. Don't put it at the same level as the estimate tab. It's a novelty.
- The "Review Council" readiness score is interesting — surface this more prominently. I want to know what's wrong with my estimate before I submit it.
- Let me tag items with "VERIFY ON SITE" so my field team knows what to measure.

---

## PRIORITY MATRIX — Sorted by Impact

### P0 — MUST FIX (Revenue blockers)
| # | Issue | Personas | Fix |
|---|-------|----------|-----|
| 1 | **No project name input before/during upload** | All 5 | Add project name field on upload page |
| 2 | **$0.00 unit costs visible** — looks broken | Mike, Sarah, Danny | Show "NEEDS PRICING" badge, auto-price from cost DB |
| 3 | **No project metadata** (bid date, client, address) | Sarah, Maria | Add project details section to estimate page header |
| 4 | **Dashboard shows no bid total** | Mike, Maria | Add total cost column to dashboard table |
| 5 | **Dashboard has no search/filter** | Mike, Maria | Add search input + status filter |
| 6 | **Can't filter estimate by trade** | Danny, Sarah | Add category filter dropdown on line items |
| 7 | **No import UI for PlanSwift/Bluebeam** | Sarah | Add import button in estimate toolbar |

### P1 — HIGH (Competitive differentiators)
| # | Issue | Personas | Fix |
|---|-------|----------|-----|
| 8 | Sub-Contractor ITB flow incomplete | Maria, Danny | Build trade package creation + sub invitation flow |
| 9 | No bid status lifecycle | Maria | Add status progression: Bidding → Submitted → Won/Lost |
| 10 | Per-trade subtotals not visible | Mike, Sarah | Show category summary at top of estimate |
| 11 | Batch verify by category | Mike, Sarah | "Approve all in [category]" button |
| 12 | Per-trade markup override | Mike | Allow markup % per category |
| 13 | Sortable columns in estimate table | Sarah | Add sort headers |

### P2 — MEDIUM (Polish)
| # | Issue | Personas | Fix |
|---|-------|----------|-----|
| 14 | Light mode for jobsite use | Danny | Theme toggle |
| 15 | Print-friendly estimate view | Mike | Print CSS |
| 16 | Confidence source explanation | Sarah | Link confidence to source sheet/area |
| 17 | AI chat panel not discoverable | Jake | Auto-open on first visit or add prominent CTA |
| 18 | Alternates support | Sarah, Maria | Line item groups with alternate tags |
| 19 | Procore connect UI | Maria | OAuth flow button in settings |
| 20 | Change order workflow | Maria | Post-award estimate amendment flow |
