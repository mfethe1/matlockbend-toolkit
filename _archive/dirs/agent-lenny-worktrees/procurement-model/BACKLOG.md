# BidCraft Construction Bid App — Backlog
_Created: 2026-02-23 | Updated: 2026-02-24_

## ✅ DONE

### ONBOARD-001: Clean-Slate Signup Onboarding (single guided sample)
- **Status:** ✅ DONE (2026-03-05, Mack)
- **Description:** New accounts now receive exactly one guided sample estimate and no duplicate onboarding projects.
- **Features delivered:**
  - Auth callback now triggers idempotent onboarding seed (`ensureUserOnboardingSample`)
  - Single-sample enforcement with DB unique partial index (`ux_estimates_one_onboarding_sample_per_user`)
  - Dashboard marks sample as **Getting Started** and shows walkthrough copy
  - Explicit delete path on dashboard/projects (Delete example)
  - Tests added for one-sample creation, duplicate prevention/deduplication, and delete route
- **Files:** `src/lib/onboarding.ts`, `src/app/auth/callback/route.ts`, `src/app/dashboard/projects/page.tsx`, `src/components/dashboard/delete-project-button.tsx`, `src/app/api/estimate/[id]/route.ts`, `supabase/migrations/20260305_onboarding_single_sample.sql`, `tests/onboarding.test.ts`, `tests/api-estimate-delete-route.test.ts`

### 3D-001: Basic 3D Floor Plan Renderer
- **Status:** ✅ DONE
- **Description:** Built interactive 3D floor plan visualization using Three.js + React Three Fiber
- **Features delivered:**
  - Room volumes rendered as colored 3D boxes based on area/perimeter data
  - Color-coded by room type (bedroom, bathroom, kitchen, etc.)
  - Interactive: click rooms for detail popup, hover highlights
  - 3D view ↔ Top-down view toggle
  - Labels and dimension annotations toggleable
  - Door and window indicators on walls
  - Orbit controls (rotate, zoom, pan)
  - Responsive with loading fallback
  - Integrated into both `/demo` and `/estimate/[id]` pages
  - Legend showing room types
- **Files:** `src/components/FloorPlan3D.tsx`
- **Dependencies added:** `three`, `@react-three/fiber`, `@react-three/drei`, `@types/three`

### PHASE1-S1: Trade Partitioning + CSI Bid Packages
- **Status:** ✅ DONE (2026-02-23, Winnie)
- **Description:** Auto-classify line items into 16 CSI MasterFormat divisions
- **Features delivered:**
  - `trade-partitioning.ts`: keyword-based classifier for Div 01-44
  - `TradePackagesView`: stacked cost bar, grid/list views, expandable items, "Send to Sub" button
  - Self-perform identification for small-scope packages
  - Integrated into estimate page as 📦 Trades tab
- **Tests:** 16/16 passing

### PHASE1-S2: Plot-to-3D World Model
- **Status:** ✅ DONE (2026-02-23, Winnie)
- **Description:** Upload site plan → AI extracts lots → 3D subdivision with houses, roads, infrastructure
- **Features delivered:**
  - `/world` page with upload zone + demo mode (Spring Lake Village 32-lot)
  - `WorldModelViewer`: Three.js scene with terrain, procedural houses, roads, underground pipes, manholes
  - House envelopes: ranch/two-story/split-level/colonial with roofs, windows, doors, driveways
  - Layer toggles, volumetric takeoff overlay, lot selection panel
- **Tests:** 13/13 passing

### PHASE1-S3: Volumetric Earthwork Engine
- **Status:** ✅ DONE (2026-02-23, Winnie)
- **Description:** Physics-based cut/fill computation from terrain mesh
- **Features delivered:**
  - `earthwork-engine.ts`: grid-based cut/fill, IDW interpolation, design surface generator, cost estimator
  - `EarthworkVisualizer`: interactive heatmap with adjustable design elevation + drainage direction
  - 8-line cost breakdown table with industry rates
- **Tests:** 19/19 passing

### H8: Lot Drilldown + Per-Lot Cost Allocation
- **Status:** ✅ DONE (2026-02-23, Winnie)
- **Description:** Lot-level cost breakdown with house envelope swapping
- **Files:** `src/components/lot-drilldown.tsx`

### VAL-001: Contextual Line Item Validation Engine
- **Status:** ✅ DONE (2026-02-23, Winnie)
- **Description:** 7-dimension validation: domain incompatibility, water-adjacent, outdoor scope, dependency graph, quantity sanity, zero-cost critical, cost dominance
- **Files:** `src/lib/line-item-validator.ts`

---

## 🔨 IN PROGRESS

### EST-WF-2026-03-10: Post-Estimate Execution Workflows + Contractor Creature Comforts
- **Status:** 🚧 IN PROGRESS (2026-03-10)
- **Requested by:** Michael
- **Scope:** Turn the estimate page into an operator-grade workspace for verification, export, outreach, change management, scheduling, cost control, and job performance tracking.
- **Execution order:** ship one thin vertical slice at a time; do not build all 10 at once.

#### EST-WF-01: Spreadsheet-style verification grid
- **Priority:** P0
- **Owner:** Lenny
- **Description:** Make verification feel like Excel. `Enter` verifies current cell, stamps verifier identity, and moves focus down to the next row.
- **Acceptance criteria:**
  - `Enter` verifies current editable verification cell and advances focus to cell below
  - Verified row stores `verifiedBy`, `verifiedAt`, and action history
  - UI shows current user name/avatar on verified rows and in audit history
  - Multi-user conflicts handled safely (last writer + visible audit trail)

#### EST-WF-02: Keyboard-first cell editing
- **Priority:** P0
- **Owner:** TBD
- **Description:** Add spreadsheet navigation/editing for quantities, unit costs, rates, and totals.
- **Acceptance criteria:**
  - `Tab` moves to next editable cell; `Shift+Tab` moves backward
  - Number/rate cells support inline editing without breaking formulas/totals
  - Dirty/edited state is visible before save/commit
  - Keyboard behavior is covered by tests

#### EST-WF-03: Sort + filter by trade
- **Priority:** P0
- **Owner:** TBD
- **Description:** Make the estimate table sortable and filterable, starting with trade and verification status.
- **Acceptance criteria:**
  - Sort by trade, cost, status, quantity, and updated time
  - Filter by trade, verified/unverified, self-perform/subcontracted
  - Filter state persists in URL or local state for refresh/share

#### EST-WF-04: PDF / CSV export
- **Priority:** P0
- **Owner:** TBD
- **Description:** Export the full estimate in contractor-friendly formats for email and handoff.
- **Acceptance criteria:**
  - One-click CSV export of estimate line items + totals
  - One-click PDF export with branded summary, trade breakdown, and verification notes
  - Export respects active filters or supports full-estimate toggle

#### EST-WF-05: Gmail + Outlook bid submission drafting
- **Priority:** P1
- **Owner:** TBD
- **Description:** Generate the right outbound email for subs/GC submission and connect to Gmail/Outlook compose flows.
- **Acceptance criteria:**
  - Render recommended email subject/body from estimate context
  - Gmail and Outlook integration path supports draft/compose with attachments
  - Sent/drafted communication linked back to estimate timeline
  - Formatting templates editable by user/admin

#### EST-WF-06: Change order workflow
- **Priority:** P1
- **Owner:** TBD
- **Description:** Support post-submission estimate revisions with explicit change-order tracking.
- **Acceptance criteria:**
  - Create change order from submitted estimate baseline
  - Edited cells are grouped into a named CO with reason and delta summary
  - Notify impacted subcontractors/parties with scoped delta exports
  - Maintain baseline vs current vs approved views

#### EST-WF-07: GC-style schedule builder with dependencies
- **Priority:** P1
- **Owner:** TBD
- **Description:** Generate a practical schedule from trades, dependencies, procurement lead times, weather, and field constraints.
- **Acceptance criteria:**
  - Tasks generated from line items/trades with dependency graph
  - Procurement/material lead time and weather buffers configurable
  - View as simple Gantt / timeline with critical-path indicators
  - Schedule updates when scope or durations change

#### EST-WF-08: Receipt / invoice ingestion for cost tracking
- **Priority:** P1
- **Owner:** TBD
- **Description:** Upload receipts, invoices, and sub bills, then assign them to the right cost code/task.
- **Acceptance criteria:**
  - Upload docs/images/PDFs for receipts and invoices
  - OCR/extraction suggests vendor, amount, date, trade, and linked estimate line/task
  - User can confirm/correct mapping before commit
  - Costs roll into job-cost dashboard

#### EST-WF-09: Estimate vs actual profitability audit
- **Priority:** P1
- **Owner:** TBD
- **Description:** Compare actual spend against estimated cost and margin targets.
- **Acceptance criteria:**
  - Planned vs actual cost by trade, line item, and overall job
  - Margin variance and profit fade/gain highlighted automatically
  - Alerts for overruns beyond configurable threshold

#### EST-WF-10: Cadence / schedule performance audit
- **Priority:** P2
- **Owner:** TBD
- **Description:** Compare actual field progress against planned schedule and keep the customer-facing timeline current.
- **Acceptance criteria:**
  - Track planned vs actual start/finish and percent complete
  - Surface slippage by task/trade with impact on downstream dependencies
  - Update customer-facing milestone forecast from actual cadence


### EXEC-2026-02-24: Gap Matrix + 48h Lane-Locked Push (Team Directive)
- **Status:** 🚧 IN PROGRESS
- **Priority Order:** 1) Breakpoints 2) Improve existing 3) New features (no scope creep)
- **Global Rule:** Every 4h pressure test from developer/customer/revenue/security/architecture perspectives; log PASS/FAIL + proof to memU.

#### P0-1 Feasibility Verifier (Block/Warn/Pass)
- **Owner:** Lenny + Rosie
- **Pass criteria:** Hard-block critical contradictions, warn low-confidence conflicts, prevent export/share when blockers exist.

#### P0-2 OAuth/Auth Reliability + E2E Green
- **Owner:** Winnie
- **Status:** 🚧 IN PROGRESS (2026-02-24 callback origin hardening completed locally; deploy verification pending)
- **Pass criteria:** Google OAuth E2E pass on prod; no localhost/invalid redirect regressions; login/logout/session refresh smoke green.
- **Latest evidence (2026-02-24 15:54 EST):**
  - **FAIL (current prod):** `GET /auth/callback` still returns `Location: https://0.0.0.0:3000/dashboard`.
  - **PASS (current prod):** `GET /login` returns `200 OK`.
  - **PASS (current prod):** `GET /dashboard` returns `307` to `/login?redirectTo=%2Fdashboard` (expected unauthenticated behavior).
- **Local fix implemented:**
  - `/auth/callback` now derives redirect base from safe request origin first, with loopback blocked in production (`localhost`, `127.0.0.1`, `0.0.0.0`).
  - Added regression tests for origin sanitization and callback origin safety.
- **Verification commands (run after deploy):**
  - `curl -sS -D - -o /dev/null https://buildbid.app/login`
  - `curl -sS -D - -o /dev/null "https://buildbid.app/auth/callback"`
  - `curl -sS -D - -o /dev/null https://buildbid.app/dashboard`
- **Expected after deploy:** `/auth/callback` Location must be `https://buildbid.app/login?error=auth` (or same-domain login), never localhost/127.0.0.1/0.0.0.0.
- **Next actions:** deploy this commit, rerun the 3 curl checks above, then run prod OAuth sign-in smoke and mark P0-2 PASS/FAIL with headers captured.

#### P0-3 Attachment Extraction Hardening (Top 10 Real Docs)
- **Owner:** Rosie
- **Pass criteria:** Top-10 docs process repeatably; confidence + fallback documented; failure modes categorized.

#### P0-4 Trade Package Auto-Assembly v1
- **Owner:** Macklemore
- **Pass criteria:** CSI package generation; scope summary + attachment bundle; ready-to-send payload schema validated.

#### P0-5 Critical Review Gate Automation (Gemini 3.1 Pro tools)
- **Owner:** Lenny + Macklemore
- **Pass criteria:** Auto gate for critical changes; fail blocks merge/deploy; review artifact logged to memU + backlog.

#### P1 Parallel Integrations
- Outlook/Gmail/Procore closed-loop orchestration
- Procore round-trip reconciliation (RFIs/submittals/change events)
- Secure agent dispensing (tenant-scoped creds, lane locks, TTL workers, audit trail, kill switch)
- World model production data path from real attachments
- Change-order diff engine (revised drawing detection + priced deltas)

### AGENT-001: Wire Real AI Extraction into World Model
- **Priority:** P0 (Critical)
- **Owner:** Winnie
- **Description:** Replace demo data in `/world` with Claude Vision lot polygon extraction from uploaded site plans/plats
- **Acceptance criteria:**
  - Upload PDF/image → Claude extracts lot boundaries, road alignments, infrastructure
  - Extracted geometry rendered in WorldModelViewer
  - Handles both subdivision plats and civil site plans

### Hourly Sub-agent Dispatch Queue (2026-02-24 14:57 EST refresh)

| Slot | Item | Priority | Assigned Owner | Hourly Deliverable | Acceptance Criteria | Required Test Evidence |
|---|---|---|---|---|---|---|
| H+1 | AGENT-002: Outlook Email Integration | P0 | Mack | OAuth + inbox read spike behind feature flag | Microsoft OAuth2 PKCE connect works; inbox list/search returns scoped messages; no secrets in logs | `npm test` for Graph client + auth callbacks; API route integration test; screenshot/log of successful connect + read |
| H+1 | AGENT-003: Subcontractor Email Outreach System | P0 | Winnie | ✅ Sub invite flow skeleton shipped from trade package UI to queued send placeholder | ✅ "Invite Subs" action now creates invite payloads (trade package + sub filters) and persists outreach placeholders (sent/opened/responded) to local storage key `bidcraft:trade-package-outreach` | ✅ `tests/trade-packages-view.component.test.ts` (action wiring) + ✅ `tests/trade-package-invites.contract.test.ts` (payload schema contract) + manual proof pending screenshot capture in interactive UI |
| H+1 | CORE-001: Project Management Dashboard | P0 | Winnie | ✅ Shipped: Kanban + project list scaffold wired to mock/supabase adapter | ✅ Board states render; status/date/value filters work; `/dashboard/projects/[projectId]` route opens | ✅ `npm run test -- tests/project-management-dashboard.test.ts` PASS; ✅ `npx playwright test tests/e2e/08-project-dashboard-navigation.spec.ts` added for nav smoke |
| H+1 | CORE-003: Centralized Database (Supabase Migration) | P0 | Mack | Initial schema + migration scripts for projects/estimates/line_items/users/activity_log | Migrations apply cleanly on fresh DB; CRUD path for one estimate end-to-end; RLS baseline policies present | Migration run output (success); DB integration test for CRUD; policy test proving unauthorized read blocked |
| H+1 | AI-001: Improved Blueprint Extraction | P0 | Rosie | Multi-pass extraction orchestration (overview→room pass→verification) with confidence output | Multi-page PDF processed; per-room confidence surfaced; low-confidence prompts emitted | Fixture-based extraction tests (single+multi-page); golden JSON diff for output schema; failure-mode log sample |
| H+1 | 3D-002: Realistic Wall/Door/Window Rendering | P0 | Lenny | QA spec + regression harness for geometry correctness in 3D viewer | Wall thickness, door/window openings, and corner joins validated against tolerances | Visual regression snapshot tests; geometry assertion test (opening dimensions); manual demo capture |

Dispatch rule: if a slot completes early, owner pulls next unowned P0 in this order: AGENT-004 → CORE-006 → AI-003.

---

## 📋 BACKLOG — PHASE 2: Agentic Framework (Ordered by Priority)

### AGENT-002: Outlook Email Integration (Communications Agent)
- **Priority:** P0 (Critical) ⭐ MICHAEL REQUESTED
- **Owner:** TBD
- **Description:** Connect to project inbox via Microsoft Graph API. Agent can read incoming emails, draft responses, and send bid packages to subcontractors.
- **Key capabilities:**
  - Read/search project inbox (Microsoft Graph API)
  - Draft bid invitation emails with scope attachments
  - Parse incoming sub quotes and slot pricing into leveling matrix
  - Intercept revised drawings from architects → trigger Change Order Engine
  - Template library for common communications (bid invite, RFI response, NTP, etc.)
- **Acceptance criteria:**
  - OAuth2 flow for Microsoft 365 account connection
  - Read inbox with search/filter
  - Draft + send emails with attachments (bid packages, scopes)
  - Email activity logged in project timeline
  - Reply parsing: extract pricing from sub bid emails
- **Technical:**
  - Microsoft Graph API (Mail.ReadWrite, Mail.Send)
  - OAuth2 PKCE flow for auth
  - Webhook for real-time incoming mail notifications
  - Email template engine (Handlebars or React Email)

### AGENT-003: Subcontractor Email Outreach System
- **Priority:** P0 (Critical) ⭐ MICHAEL REQUESTED
- **Owner:** TBD
- **Description:** Automated outreach to subcontractors for bid solicitation. Given a trade package, find relevant subs and invite them to bid.
- **Key capabilities:**
  - Subcontractor database (name, trade, email, region, past performance)
  - Match trade packages to qualified subs by CSI division + region
  - Generate personalized bid invitation emails with scope summary
  - Track outreach status: sent → opened → responded → bid received
  - Follow-up automation: reminder emails at configurable intervals
  - Bid deadline tracking + extension requests
- **Acceptance criteria:**
  - Sub database CRUD (add/edit/import CSV)
  - "Invite Subs" button on each trade package → auto-generates invites
  - Email tracking dashboard (sent, opened, clicked, responded)
  - Configurable follow-up sequences (Day 3, Day 7 reminders)
  - Opt-out/unsubscribe handling
- **Technical:**
  - SendGrid or Resend for transactional email
  - Open/click tracking pixels
  - Sub database in Supabase
  - CSV import for bulk sub onboarding

### AGENT-004: Procore Integration (Operations Agent)
- **Priority:** P1
- **Owner:** TBD
- **Description:** Bi-directional sync with Procore. Push approved estimates into Procore Budgets, create Prime Contracts, stage Change Orders.
- **Acceptance criteria:**
  - OAuth2 connection to Procore account
  - Push estimate → Procore Budget with line items mapped to cost codes
  - Pull Procore project data (RFIs, submittals, change events)
  - Sync status indicator on estimates
- **Technical:**
  - Procore REST API v1 (OAuth2)
  - Webhook receiver for Procore events
  - Cost code mapping engine (CSI → Procore format)

### AGENT-005: 4D Scheduling Integration (Timeline Agent)
- **Priority:** P2
- **Owner:** TBD
- **Description:** Merge 3D spatial geometry with the 4th dimension (Time). Auto-generate construction sequence schedules.
- **Key capabilities:**
  - Physical sequencing rules engine (underground before slab, framing before MEP rough-in, etc.)
  - Generate CPM schedule from trade packages + sequencing rules
  - Export to MS Project / Primavera P6 format (.xml)
  - Visual 4D timeline: scrub through time to see construction progress on 3D model
- **Acceptance criteria:**
  - Auto-generated Gantt chart from estimate data
  - Construction logic rules enforced (can't roof before framing)
  - Export to .xml (MS Project compatible)
  - 4D playback in World Model viewer

### AGENT-006: Agentic Change Order Engine
- **Priority:** P1
- **Owner:** TBD
- **Description:** Detect revised drawings, compute geometric deltas, price only what changed.
- **Acceptance criteria:**
  - Upload revised plan → diff against original
  - Visual overlay showing what changed
  - Auto-priced Change Order document
  - Push to Procore for GC approval

### AGENT-007: Automated AIA G702/G703 Progress Billing
- **Priority:** P2
- **Owner:** TBD
- **Description:** Tie estimate to schedule. Auto-generate monthly AIA pay applications based on % completion.
- **Acceptance criteria:**
  - AIA G702 (Summary) + G703 (Detail) auto-generated
  - % completion pulled from schedule/Procore milestones
  - Retention tracking (standard 10%)
  - PDF export matching official AIA form layout

### AGENT-008: Supplier RFQ Generation
- **Priority:** P2
- **Owner:** TBD
- **Description:** Convert material takeoffs into live Requests for Quote sent to suppliers (HD Supply, Fastenal, local lumber yards).
- **Acceptance criteria:**
  - Material list extraction from estimate
  - RFQ template with quantities, specs, delivery requirements
  - Send via email or supplier API
  - Response parsing + price comparison matrix

### AGENT-009: Live Cost Index Feed
- **Priority:** P3
- **Owner:** TBD
- **Description:** Index material pricing to ENR Construction Cost Index or RSMeans monthly updates. Keep estimates current.
- **Acceptance criteria:**
  - ENR CCI or RSMeans API integration
  - Auto-adjust material unit costs based on index changes
  - "Last updated" badge on estimates
  - Historical price trend graphs per material

### AGENT-010: Permit Package Assembly
- **Priority:** P3
- **Owner:** TBD
- **Description:** Auto-draft permit applications from estimate + plans + site data.
- **Acceptance criteria:**
  - Merge estimate, 3D plans, site data into permit form
  - Municipal API connections where available
  - PDF package output for manual submission

---

## 📋 BACKLOG — Revenue & Growth Features

### REV-001: Subcontractor Bid Portal
- **Priority:** P1
- **Owner:** TBD
- **Description:** Secure portal where subs log in, view their scope, ask questions, and submit bids. GC sees all bids in leveling workspace.
- **Acceptance criteria:**
  - Unique invite links per sub per trade package
  - Sub portal: view scope, download plans, submit bid, ask clarifications
  - GC dashboard: side-by-side bid comparison, auto-leveling
  - Automated reminders for approaching deadlines
- **Revenue model:** Freemium — 3 projects free, then $49/mo per seat

### REV-002: White-Label / GC Branding
- **Priority:** P2
- **Description:** Let GCs customize estimates, bid packages, and the sub portal with their company branding (logo, colors, letterhead).
- **Acceptance criteria:**
  - Upload company logo + set brand colors
  - All exports (PDF, email, portal) reflect GC branding
  - Custom domain for sub portal (bids.smithconstruction.com)

### REV-003: Pre-Built Template Library
- **Priority:** P2
- **Description:** Library of estimate templates by project type (SFR, multi-family, commercial TI, site work, etc.) that users can start from.
- **Acceptance criteria:**
  - 10+ templates covering major project types
  - Template includes: default line items, typical quantities, category structure
  - "Use Template" flow → pre-populated estimate

### REV-004: Estimating API for Integrations
- **Priority:** P3
- **Description:** REST API that other platforms (Procore, PlanHub, iSqFt) can call to get instant estimates from uploaded plans.
- **Acceptance criteria:**
  - API key management
  - POST /api/estimate with file → returns JSON estimate
  - Rate limiting + usage tracking
  - API docs + Postman collection

### REV-005: Referral / Sub Marketplace
- **Priority:** P3
- **Description:** Marketplace connecting GCs with pre-vetted subs. Subs pay to be listed. GCs search by trade, region, rating.
- **Revenue model:** $99/mo sub listing + 1% transaction fee on awarded bids

---

## 📋 BACKLOG — Intelligence & Analytics

### INTEL-001: Win Rate Prediction
- **Priority:** P2
- **Description:** ML model predicting likelihood of winning a bid based on historical data, pricing vs. market, competition analysis.
- **Acceptance criteria:**
  - Win probability score (0-100%) on each estimate
  - Key factors influencing score
  - Suggestions to improve win rate (adjust pricing, highlight differentiators)

### INTEL-002: Market Rate Benchmarking
- **Priority:** P1
- **Description:** Compare estimate pricing against market rates by region and project type. Flag items above/below market.
- **Acceptance criteria:**
  - Benchmark database from public bid data + RSMeans
  - Per-item: "Above market", "At market", "Below market" badges
  - Regional heat map of construction costs

### INTEL-003: Competitor Analysis
- **Priority:** P3
- **Description:** Track competitor pricing patterns from public bid openings and past project data.
- **Acceptance criteria:**
  - Public bid tab scraping (state/county procurement sites)
  - Competitor profiles with historical bid data
  - Price positioning recommendations

### 3D-002: Realistic Wall/Door/Window Rendering
- **Priority:** P0 (Critical)
- **Description:** Replace box-based rooms with proper wall segments, door openings, and window cutouts. Walls should be thin planes with gaps for doors/windows, not solid cubes.
- **Acceptance criteria:**
  - Walls rendered as thin geometry (6" thick)
  - Door openings cut out of walls (3' wide × 6'8" tall)
  - Window openings cut out at standard heights (2'6" AFF, 3' × 4' typical)
  - Proper wall-to-wall connections (no gaps at corners)

### 3D-003: Texture & Material System
- **Priority:** P1
- **Description:** Add realistic materials: wood grain for floors, tile patterns for bathrooms, drywall texture for walls, roof shingles, etc.
- **Acceptance criteria:**
  - Floor textures vary by room type (hardwood, tile, carpet, concrete)
  - Wall paint / drywall finish
  - At least 5 distinct material types visually distinguishable

### 3D-004: Intelligent Room Layout Algorithm
- **Priority:** P1
- **Description:** Replace the current simple grid packing with an intelligent layout that creates realistic floor plans (adjacent rooms share walls, hallways connect rooms, proper spatial relationships).
- **Acceptance criteria:**
  - Rooms share walls (no gaps between adjacent rooms)
  - Kitchen/dining adjacency preserved
  - Hallway connections generated
  - Garage attached to exterior
  - Bathrooms near bedrooms

### 3D-005: Blueprint Image Overlay
- **Priority:** P1
- **Description:** Allow the uploaded blueprint image to be displayed as a ground-plane overlay beneath the 3D model for visual comparison/validation.
- **Acceptance criteria:**
  - Blueprint image rendered as textured ground plane
  - Opacity slider to fade between blueprint and 3D
  - Scale/position adjustment controls

### 3D-006: Room Editing in 3D View
- **Priority:** P2
- **Description:** Allow users to click a room and edit its dimensions, door/window counts, and properties directly in the 3D view.
- **Acceptance criteria:**
  - Click room → edit panel slides in
  - Change width/depth → room geometry updates in real-time
  - Add/remove doors and windows
  - Changes reflect in estimate cost calculations

### 3D-007: Measurement Tool
- **Priority:** P2
- **Description:** Click-to-measure tool for distances between any two points in the 3D view. Shows dimension lines with feet/inches labels.
- **Acceptance criteria:**
  - Click two points → dimension line appears
  - Distance shown in feet and inches
  - Multiple measurements can be active simultaneously
  - Clear all measurements button

### 3D-008: Export 3D Model (GLB/GLTF)
- **Priority:** P3
- **Description:** Export the generated 3D floor plan as a .glb or .gltf file for use in other 3D software (Blender, SketchUp, etc.).
- **Acceptance criteria:**
  - Export button generates downloadable .glb file
  - Materials and colors preserved
  - Room names embedded as metadata

### 3D-009: Multi-Story Support
- **Priority:** P2
- **Description:** Support multi-story buildings with floor selector (toggle visibility of each floor) and stacked 3D rendering.
- **Acceptance criteria:**
  - Floor selector UI (Floor 1, Floor 2, etc.)
  - Exploded view option (floors separated vertically)
  - Stairway indicators between floors

---

## 📋 BACKLOG — 3D Object Extraction (Image → 3D Model)

### 3D-EXT-001: SAM 3D Objects Integration (Photo → 3D Construction Models)
- **Priority:** P1
- **Description:** Integrate Meta's SAM 3D Objects to extract 3D models from construction site photos. A user uploads a photo of equipment, pipes, structures → we reconstruct them as 3D meshes (.glb) and display in the viewer.
- **Research findings:**
  - **Meta SAM 3D Objects** (Nov 2025, open source): Single-image to full 3D mesh (geometry + texture + layout). Handles real-world clutter/occlusion. GitHub: `facebookresearch/sam-3d-objects`
  - **Requires:** Linux + NVIDIA GPU (32GB+ VRAM) — can't run on Mac Mini locally
  - **Deployment options:**
    1. Run on cloud GPU (RunPod, Lambda, Modal) — ~$0.50-1.00/inference
    2. Use Meta's free demo API at `aidemos.meta.com/segment-anything/editor/convert-image-to-3d`
    3. Use Meshy.ai API ($20/mo Pro plan, image-to-3D endpoint)
    4. Use Tripo3D API (pay-per-use, fast inference)
  - **Output format:** Gaussian splat (.ply) or mesh (.glb/.obj)
- **Construction use cases:**
  - Photograph a manhole, pipe section, pump → get 3D model for estimate visualization
  - Photo of excavation → 3D terrain model
  - Photo of formwork → structural volume estimation
  - Jobsite progress photos → 3D diff comparison
- **Acceptance criteria:**
  - Upload construction site photo
  - AI segments objects (pipes, manholes, equipment, structures)
  - Each object reconstructed as 3D mesh
  - 3D meshes displayed in the existing Three.js viewer
  - Optional: overlay 3D objects onto the floor plan

### 3D-EXT-002: Cloud GPU Pipeline for SAM 3D
- **Priority:** P2
- **Description:** Set up a serverless GPU pipeline (Modal/RunPod) to run SAM 3D Objects inference on demand, with results cached and served via API.
- **Acceptance criteria:**
  - API endpoint: POST /api/photo-to-3d with image → returns .glb URL
  - GPU cold start < 30 seconds
  - Inference < 15 seconds per object
  - Results cached in R2/S3

### 3D-EXT-003: Meshy.ai API Integration (Fallback)
- **Priority:** P2
- **Description:** Integrate Meshy.ai's Image-to-3D API as a simpler/faster alternative to self-hosted SAM 3D. Good for initial MVP.
- **Acceptance criteria:**
  - API key configured
  - Image upload → 3D model in ~60 seconds
  - Preview in Three.js viewer
  - .glb download option

---

## 📋 BACKLOG — Core Platform Features

### CORE-001: Project Management Dashboard
- **Priority:** P0 (Critical)
- **Description:** Central dashboard for managing multiple bid projects with status tracking, scheduling, and resource allocation.
- **Acceptance criteria:**
  - Project list with filters (status, date, value)
  - Kanban board view (Draft → In Progress → Review → Submitted → Won/Lost)
  - Project detail page with timeline and milestones
  - Due date alerts and reminders

### CORE-002: Multi-Agent Collaboration System
- **Priority:** P1
- **Description:** API layer enabling multiple AI agents to contribute to estimates simultaneously (research, costing, validation).
- **Acceptance criteria:**
  - Agent action API (submit line items, flag issues, request review)
  - Activity feed showing agent contributions
  - Conflict resolution for overlapping edits
  - Audit trail for all agent actions

### CORE-003: Centralized Database (Supabase Migration)
- **Priority:** P0 (Critical)
- **Description:** Migrate from in-memory/mock data to Supabase with proper schema for projects, estimates, line items, users, and audit trails.
- **Acceptance criteria:**
  - Supabase schema deployed (projects, estimates, line_items, users, activity_log)
  - All CRUD operations wired to Supabase
  - Row-level security policies
  - Migration scripts for existing data

### CORE-004: User Auth & Role-Based Permissions
- **Priority:** P1
- **Description:** Authentication system with role-based access controls (Admin, Estimator, Reviewer, Viewer).
- **Acceptance criteria:**
  - Supabase Auth integration (email/password + Google OAuth)
  - Roles: Admin (full), Estimator (create/edit), Reviewer (comment/approve), Viewer (read-only)
  - Permission checks on all API routes
  - User invitation flow

### CORE-005: Real-Time Monitoring & Alerts
- **Priority:** P2
- **Description:** Dashboard for monitoring estimate generation progress, system health, and flagging issues proactively.
- **Acceptance criteria:**
  - Extraction progress indicator (% complete)
  - Cost anomaly detection (line items >2σ from baseline)
  - System health panel (API status, DB connections)
  - Email/Telegram alerts for critical issues

### CORE-006: PDF Export Engine
- **Priority:** P1
- **Description:** Generate professional PDF estimates with cover page, summary, detailed line items, room breakdown, and 3D floor plan screenshot.
- **Acceptance criteria:**
  - Cover page with company branding
  - Executive summary with totals and key metrics
  - Detailed line item tables by category
  - Room breakdown with 3D view screenshot
  - Footer with page numbers and date

### CORE-007: Excel/CSV Export
- **Priority:** P1
- **Description:** Export line items to Excel (.xlsx) with formatting, formulas, and category sheets.
- **Acceptance criteria:**
  - Formatted Excel with category tabs
  - Formulas for subtotals and markups
  - CSV alternative for simple export
  - Includes all metadata (confidence scores, sources)

### CORE-008: Cost Database Expansion
- **Priority:** P1
- **Description:** Expand from 130 embedded cost items to 500+ with real-world pricing data and regional granularity.
- **Acceptance criteria:**
  - 500+ cost items across all CSI divisions
  - Regional multipliers for all 50 states + major metros
  - Last-updated timestamps on all pricing
  - Ability to import/update from external sources

### CORE-009: Bid Comparison / Leveling
- **Priority:** P2
- **Description:** Side-by-side comparison of multiple bid estimates for the same project (from different subs or estimate revisions).
- **Acceptance criteria:**
  - Select 2-4 estimates to compare
  - Category-by-category delta view
  - Outlier highlighting
  - Normalized view (adjusting for scope differences)

### CORE-010: Subcontractor Portal
- **Priority:** P3
- **Description:** Invite subcontractors to view scope packages and submit their own bids through a secure portal.
- **Acceptance criteria:**
  - Unique invite links per sub per package
  - Sub can view scope, ask clarifications, submit bid
  - GC sees all bids in leveling workspace
  - Automated reminder emails

---

## 📋 BACKLOG — AI/Intelligence Features

### AI-001: Improved Blueprint Extraction
- **Priority:** P0 (Critical)
- **Description:** Enhance the Claude Vision extraction pipeline for better accuracy on room identification, dimensions, and element counting.
- **Acceptance criteria:**
  - Multi-pass extraction (overview → room-by-room → verification)
  - Confidence thresholds with user verification prompts
  - Support for multi-page PDF blueprints
  - Handle mechanical, electrical, and plumbing sheets

### AI-002: Historical Cost Learning
- **Priority:** P2
- **Description:** Learn from past estimates to improve cost predictions. Track actual vs. estimated costs when available.
- **Acceptance criteria:**
  - Store completed estimates with outcome data
  - Adjust confidence scores based on historical accuracy
  - Surface "similar past projects" for reference

### AI-003: Scope Gap Detection
- **Priority:** P1
- **Description:** AI reviews estimates for missing scope items (e.g., no insulation line item, missing permits, missing HVAC).
- **Acceptance criteria:**
  - Checklist of expected items by project type
  - Warning banners for missing categories
  - Suggestions for items to add with estimated costs

---

_Total items: 47 | Done: 6 | In Progress: 1 | Backlog: 40_
_Phase 1 COMPLETE. Phase 2 priority: AGENT-002 (Outlook) → AGENT-003 (Sub Outreach) → AGENT-004 (Procore)_

---

## 🧪 Customer Interview Loop — Pass 2 Verification (2026-03-05)

### CUST-INT status board
- [ ] CUST-INT-015: Scope freeze + delta accountability | priority=P0 | status=PARTIAL | evidence=`src/lib/estimate-governance.ts`, `tests/security/estimate-ledger-immutability.test.ts`, `tests/api/estimate-approval-route.test.ts`
  - Gap: missing explicit baseline snapshot UX + unresolved-delta acknowledgment gate before handoff.
- [ ] CUST-INT-016: Trade submission cockpit + immutable handoff receipt | priority=P0 | status=PARTIAL | evidence=`e6fe863`, `src/app/itb/[token]/page.tsx`, `src/app/dashboard/itb-comparison/page.tsx`, `tests/api/itb-routes.test.ts`
  - Gap: no one-screen readiness cockpit + checksum receipt artifact.
- [ ] CUST-INT-017: Exception playbooks + SLA | priority=P1 | status=NOT STARTED | evidence=none found in code/tests/commits
- [ ] CUST-INT-018: Executive margin bridge packet | priority=P1 | status=NOT STARTED | evidence=none found in code/tests/commits
- [ ] CUST-INT-019: Field constructability gate | priority=P1 | status=NOT STARTED | evidence=none found in code/tests/commits
- [ ] CUST-INT-020: Role-based trial activation rails | priority=P1 | status=NOT STARTED | evidence=none found in code/tests/commits

### New regressions found (Pass 2)
- [ ] CUST-INT-REG-001: Public token share links may fail customer CSV export (`/share/[token]` path does not guarantee estimate-id resolution for `/api/estimate/[id]/export`) | priority=P0 | owner=@backend | due_sprint=SPRINT-1 | last_updated=2026-03-05T22:04:00Z
- [ ] CUST-INT-REG-002: Export route hard-blocks unapproved estimates; may break early customer interview loop handoff without explicit UX/decision | priority=P1 | owner=@pm | due_sprint=SPRINT-1 | last_updated=2026-03-05T22:04:00Z

Verification artifact: `reviews/customer-interviews/2026-03-05-pass2-verification.md`

---

## 🧪 Customer Interview Loop — Pass 1 Discovery (2026-03-06)

### New items from 6-perspective simulated customer interviews

- [ ] CUST-INT-021: Drawing access from ITB invite links | priority=P0 | owner=Winnie | model=sonnet-4-6 | AC: Sub clicking invite token can view/download project drawings; file serving endpoint scoped to invited trades
- [ ] CUST-INT-022: Bid submission confirmation + amendment flow | priority=P1 | owner=Winnie | model=sonnet-4-6 | AC: Sub gets confirmation receipt with ID; can amend bid before deadline; GC sees version history
- [ ] CUST-INT-023: Bid leveling workspace (scope-normalized comparison) | priority=P0 | owner=Winnie | model=opus-4-6 | AC: Side-by-side sub bids with exclusion tracking, scope normalization, qualification notes
- [ ] CUST-INT-024: Low-confidence item resolution queue | priority=P0 | owner=Rosie | model=sonnet-4-6 | AC: Extraction produces ordered review queue; estimator resolves items inline; confidence updates real-time
- [ ] CUST-INT-025: Cost provenance / audit trail per line item | priority=P0 | owner=Macklemore | model=sonnet-4-6 | AC: Every line item stores source (cost DB entry, regional multiplier, historical ref); viewable + exportable
- [ ] CUST-INT-026: Real-time margin control layer | priority=P0 | owner=Winnie | model=opus-4-6 | AC: Set target margin per project/trade; live margin bar; alert when below threshold
- [ ] CUST-INT-027: Post-onboarding activation flow | priority=P0 | owner=Winnie | model=sonnet-4-6 | AC: After sample deletion wizard: Upload Plans / Use Template / Import CSV paths; tracks first-value
- [ ] CUST-INT-028: Upload reliability hardening to 99%+ | priority=P0 | owner=Macklemore | model=sonnet-4-6 | AC: 100/100 automated uploads pass cross-browser; Safari/mobile verified; error recovery with retry
- [ ] CUST-INT-029: Constructability rules engine | priority=P1 | owner=Lenny | model=sonnet-4-6 | AC: Flag impossible sequences, utility conflicts, clearance issues; warnings surfaced pre-export
- [ ] CUST-INT-030: Pricing page + plan tiers | priority=P1 | owner=Winnie | model=sonnet-4-6 | AC: Public /pricing page with tier comparison; Stripe checkout; free tier limits enforced

### Priority reprioritization recommendations
- CORE-009 (Bid Leveling): P2 → P0 — GC PMs won't adopt without it
- AGENT-009 (Live Cost Index): P3 → P1 — CFO/lender credibility depends on recognized cost indices

Discovery artifact: `reviews/customer-interviews/2026-03-06-pass1-discovery.md`

### Current Board Snapshot (2026-02-24 16:00 EST)
- ? Shipped slices (awaiting table evidence normalization):
  - AGENT-003 H+1 Invite Subs flow + payload/test contracts (6b26a43)
  - CORE-001 H+1 Dashboard Kanban scaffold + tests (c93740)
  - P0-2 OAuth hardening commits pushed (17244f6, 3d9fa4a) � pending post-deploy curl proof to close
- ?? Active P0 queue:
  - AGENT-002 Outlook integration (Mack)
  - CORE-003 Supabase migration + RLS baseline (Mack)
  - AI-001 extraction hardening top-10 docs (Rosie)
  - 3D-002 geometry QA harness (Lenny)
  - P0-1 feasibility verifier (Lenny + Rosie)
  - P0-4 trade package auto-assembly v1 (Mack)
  - P0-5 critical-review gate automation (Lenny + Mack)
- ?? Rule: if any lane goes idle, pull next item from Hourly Sub-agent Dispatch Queue immediately and log proof in memU.


### CUST-INT-QB-001: QuickBooks Integration
- **Status:** 🔴 NOT STARTED
- **Priority:** P0 — Direct customer request (2026-03-06)
- **Description:** Integrate with QuickBooks so users can sync estimates → invoices → actual costs. This closes the estimate-to-reality loop that contractors need.
- **Scope:**
  - QuickBooks Online API OAuth2 connection
  - Export estimate as QBO invoice/bill
  - Import actual costs from QBO and display variance against original estimate
  - Cost code mapping (BuildBid categories → QBO chart of accounts)
- **Customer Signal:** Potential customer explicitly asked for this
- **Owner:** TBD
- **Model:** TBD
- **Acceptance Criteria:**
  - [ ] User can connect QBO account via OAuth
  - [ ] User can push a finalized estimate to QBO as a draft invoice
  - [ ] User can pull actual costs from QBO and see estimate vs. actual dashboard

### CUST-INT-PM-001: Project Planning & Tracking
- **Status:** 🔴 NOT STARTED
- **Priority:** P0 — Direct customer request (2026-03-06)
- **Description:** Add project timeline, milestone tracking, and progress monitoring so BuildBid goes beyond estimating into project management.
- **Scope:**
  - Project dashboard with status tracking (not started → in progress → complete)
  - Timeline/Gantt-style view of construction phases
  - Milestone creation and tracking
  - Budget burn-down chart (estimated vs. spent over time)
  - Photo/document attachment per phase
- **Customer Signal:** Potential customer explicitly asked for project planning and tracking
- **Owner:** TBD
- **Acceptance Criteria:**
  - [ ] User can create a project from a finalized estimate
  - [ ] User can define phases/milestones with dates
  - [ ] Dashboard shows progress percentage and budget status

### CUST-INT-EAC-001: Estimate vs. Actual Cost Tracking
- **Status:** 🔴 NOT STARTED
- **Priority:** P0 — Direct customer request (2026-03-06)
- **Description:** Track actual costs against the original estimate in real-time. This is the core value loop — did the estimate hold up?
- **Scope:**
  - Per-line-item actual cost entry (manual or QBO sync)
  - Variance highlighting (over/under budget per category)
  - Running project cost summary with % complete
  - Historical accuracy tracking (over time, how accurate are our estimates?)
  - Export variance report
- **Customer Signal:** Potential customer explicitly asked for estimate vs. actual sync
- **Owner:** TBD
- **Acceptance Criteria:**
  - [ ] User can enter actual costs against any line item
  - [ ] Dashboard shows variance per category and overall
  - [ ] Historical accuracy score computed across completed projects

---

## 🧪 Customer Interview Loop — Pass 2 Verification (2026-03-06)

Verification artifact: `reviews/customer-interviews/2026-03-06-pass2-verification.md`

### Verification status updates (open CUST-INT items)
- [ ] CUST-INT-015: Scope freeze + delta accountability | priority=P0 | status=PARTIAL | evidence=`src/lib/estimate-governance.ts`, `tests/security/estimate-ledger-immutability.test.ts`, `tests/api/estimate-approval-route.test.ts`
- [ ] CUST-INT-016: Trade submission cockpit + immutable handoff receipt | priority=P0 | status=PARTIAL | evidence=`e6fe863`, `src/app/itb/[token]/page.tsx`, `src/app/dashboard/itb-comparison/page.tsx`, `tests/api/itb-routes.test.ts`
- [ ] CUST-INT-017: Exception playbooks + SLA | priority=P1 | status=NOT STARTED | evidence=none
- [ ] CUST-INT-018: Executive margin bridge packet | priority=P1 | status=NOT STARTED | evidence=none
- [ ] CUST-INT-019: Field constructability gate | priority=P1 | status=NOT STARTED | evidence=none
- [ ] CUST-INT-020: Role-based trial activation rails | priority=P1 | status=NOT STARTED | evidence=none
- [ ] CUST-INT-021: Drawing access from ITB invite links | priority=P0 | status=NOT STARTED | evidence=`src/app/itb/[token]/page.tsx` (no verified drawing download endpoint)
- [ ] CUST-INT-022: Bid submission confirmation + amendment flow | priority=P1 | status=PARTIAL | evidence=`tests/api/itb-routes.test.ts` (submit path), missing amendment/version UX proof
- [ ] CUST-INT-023: Bid leveling workspace (scope-normalized comparison) | priority=P0 | status=PARTIAL | evidence=`src/app/dashboard/itb-comparison/page.tsx` (MVP table)
- [ ] CUST-INT-024: Low-confidence item resolution queue | priority=P0 | status=NOT STARTED | evidence=none
- [ ] CUST-INT-025: Cost provenance / audit trail per line item | priority=P0 | status=PARTIAL | evidence=`src/app/share/[id]/page.tsx` line-item `source` field, no full audit/export trail
- [ ] CUST-INT-026: Real-time margin control layer | priority=P0 | status=PARTIAL | evidence=`src/app/share/[id]/page.tsx` markup+margin controls, missing target-margin alert layer
- [ ] CUST-INT-027: Post-onboarding activation flow | priority=P0 | status=NOT STARTED | evidence=`src/lib/onboarding.ts` sample seed only
- [ ] CUST-INT-028: Upload reliability hardening to 99%+ | priority=P0 | status=PARTIAL | evidence=commits `0cd7302`, `09f2689`, `5090997`, `b1d6a90`; 100/100 cross-browser proof pending
- [ ] CUST-INT-029: Constructability rules engine | priority=P1 | status=NOT STARTED | evidence=none
- [ ] CUST-INT-030: Pricing page + plan tiers | priority=P1 | status=NOT STARTED | evidence=no `/pricing` app route
- [ ] CUST-INT-QB-001: QuickBooks Integration | priority=P0 | status=NOT STARTED | evidence=none
- [ ] CUST-INT-PM-001: Project Planning & Tracking | priority=P0 | status=PARTIAL | evidence=`src/app/dashboard/projects` exists, full milestone/timeline scope missing
- [ ] CUST-INT-EAC-001: Estimate vs. Actual Cost Tracking | priority=P0 | status=NOT STARTED | evidence=none

### Reopened / regression status
- [ ] CUST-INT-REG-001: Public token share export path mismatch | priority=P0 | status=UNVERIFIED (REOPENED) | evidence=`src/app/share/[id]/page.tsx`, `src/app/api/estimate/[id]/export/route.ts`, `src/lib/auth-utils.ts`
- [ ] CUST-INT-REG-002: Export approval hard-gate friction in early customer loop | priority=P1 | status=OPEN | evidence=`src/app/api/estimate/[id]/export/route.ts`
- [ ] CUST-INT-REG-003: World model discoverability regression after nav link removal | priority=P1 | status=OPEN | evidence=commit `6326ffc`

### Verification test proof
- `npm -s test -- tests/api/itb-routes.test.ts tests/api/estimate-approval-route.test.ts tests/security/estimate-ledger-immutability.test.ts tests/api/share-allowed-view-enforcement.test.ts`
- Result: **7/7 tests passing** (2026-03-06)
