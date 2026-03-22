# True Customer Interview Loop — Pass 1 Discovery
_Date: 2026-03-06 | Interviewer: Lenny (QA) | Product: BidCraft (buildbid.app)_

## Product Context Snapshot
- 47 backlog items (6 done, 1 in progress, 40 backlog)
- Recent work: auth hardening, upload pipeline fixes, ITB invite/comparison MVP, onboarding single-sample, SEO, estimate governance/ledger, security fixes
- Key shipped features: 3D floor plan, trade partitioning, world model, earthwork engine, onboarding flow
- Key gaps: no Outlook integration yet, no Procore sync, no PDF export, no real cost DB, no multi-story, sub portal stub only

---

## Interview 1: Subcontractor (Electrical/Plumbing)

### Top 3 Pains
1. **Scope clarity is poor** — ITB invite token page (`/itb/[token]`) shows trade package summary but lacks detailed spec sheets, drawing sheet references, or addenda. I don't know exactly what I'm bidding. (P0)
2. **No plan access from invite** — I get a scope summary but can't view or download the actual drawings from the invite link. I have to call the GC and ask for plans. (P0)
3. **Bid submission is a dead end** — After submitting via the ITB form, I get no confirmation email, no receipt number, no way to verify my bid was recorded or amend it before deadline. (P1)

### Top 2 Delights
1. Trade package breakdown by CSI division is clean — I can immediately see what's in my scope vs. adjacent trades.
2. The concept of automated bid invitations saves me from checking email/PlanHub/iSqFt constantly.

### Blocker That Stops Adoption
No drawing access from the invite link. Subs won't bid blind. This is a hard stop.

### Evidence
- `/itb/[token]` page, `src/app/itb/[token]/page.tsx`
- Trade package view (`TradePackagesView`) — "Send to Sub" button
- No file attachment serving endpoint from ITB context

---

## Interview 2: General Contractor PM

### Top 3 Pains
1. **No bid leveling workspace** — I can see the ITB comparison page (`/dashboard/itb-comparison`) but it's an MVP table. I need normalized scope-vs-scope comparison, exclusion tracking, and qualification notes per sub. (P0)
2. **No communication trail** — Outlook/email integration (AGENT-002) isn't built yet. I'm managing bid comms outside the tool, which means BidCraft only has half the picture. (P1)
3. **No schedule tie-in** — I can't connect the estimate to a schedule. When I'm leveling bids, I need to know which sub can meet my milestone dates. No 4D scheduling or even basic milestone fields. (P2)

### Top 2 Delights
1. Project management dashboard Kanban (CORE-001) is a good start for tracking bid status across projects.
2. Trade partitioning auto-classifying into CSI divisions is exactly what I'd do manually — saves an hour per project.

### Blocker That Stops Adoption
No real bid leveling. If I can't compare sub bids side-by-side with scope normalization, I'll stay in Excel.

### Evidence
- `/dashboard/itb-comparison/page.tsx` — basic table only
- AGENT-002 not started
- CORE-009 (Bid Comparison/Leveling) in backlog at P2

---

## Interview 3: Estimator / Precon Lead

### Top 3 Pains
1. **Confidence scores aren't actionable** — The extraction pipeline produces confidence but there's no workflow to resolve low-confidence items. I need a queue: "Review these 12 items before this estimate is trustworthy." (P0)
2. **No audit trail for cost basis** — Line items have costs but I can't trace WHERE the number came from (which cost DB entry, which regional multiplier, which historical project). Auditability is non-negotiable for bid defense. (P0)
3. **130 cost items is laughable** — CORE-008 (500+ items) is in backlog. With 130 items, half my estimate will be "uncategorized" or wrong unit costs. I'd have to manually override everything, defeating the purpose. (P1)

### Top 2 Delights
1. The validation engine (VAL-001) catching domain incompatibilities and zero-cost criticals is genuinely useful — that's QA I'd normally do manually at 2 AM.
2. Multi-pass extraction concept (AI-001) is the right architecture. If it works, it'll be the best in class.

### Blocker That Stops Adoption
No cost source traceability. If I can't defend every number to an owner or auditor, I can't use this tool on real bids.

### Evidence
- `src/lib/line-item-validator.ts` — validation exists but no resolution workflow
- No cost provenance metadata in line item schema
- CORE-008 in backlog (P1)

---

## Interview 4: CFO / Owner

### Top 3 Pains
1. **No margin control layer** — I can't set target margins per project or trade, see live margin impact as line items change, or get alerts when margin erodes below threshold. (P0)
2. **No cost-to-complete tracking** — Estimates exist in isolation. Once a project starts, there's no connection between estimated cost and actual spend. I need budget-vs-actual. (P1)
3. **Pricing explainability for lenders** — When I bring this estimate to a bank for a construction loan, they want to see RSMeans-comparable unit costs with regional adjustments. The current output doesn't reference any recognized cost index. (P1)

### Top 2 Delights
1. Earthwork engine cost breakdown is exactly the format I'd present to a lender — quantities × unit rate with totals.
2. Auto-generated estimates from blueprints could cut my precon cycle from 2 weeks to 2 days if accurate.

### Blocker That Stops Adoption
No margin visibility. If I can't see my margin in real-time as the estimate builds, this is a toy, not a business tool.

### Evidence
- No margin/markup configuration UI found in codebase
- `estimate-governance.ts` handles approvals but not margin targets
- AGENT-009 (Live Cost Index) at P3 — too low priority for lender credibility

---

## Interview 5: Field Superintendent

### Top 3 Pains
1. **3D model doesn't reflect buildable reality** — Box rooms with no wall thickness, no framing members, no MEP rough-in space. I can't use this to plan field work. (P1)
2. **No constructability flags** — The system doesn't warn when the design implies impossible sequences (e.g., underground utility conflicts, insufficient crane clearance, foundation on fill without compaction). (P1)
3. **No site logistics layer** — Where does the dumpster go? Material staging? Crane swing radius? The world model has terrain but no site logistics. (P2)

### Top 2 Delights
1. Earthwork cut/fill visualization is genuinely useful for grading planning.
2. World model concept with lot-level drilldown would save me from redoing take-offs in the field.

### Blocker That Stops Adoption
If the 3D model doesn't match buildable reality closely enough, field teams will ignore it entirely. The current box model is a demo, not a tool.

### Evidence
- 3D-002 (walls/doors/windows) at P0 — correct priority but not shipped
- No constructability rules engine in codebase
- World model (`/world`) has terrain but no logistics layer

---

## Interview 6: New Customer Trial User

### Top 3 Pains
1. **Onboarding sample is a single guided estimate — then what?** — After I delete the sample, I'm staring at an empty dashboard. No wizard for "Create Your First Real Project", no import flow, no template picker. (P0)
2. **Upload flow is fragile** — Recent commits show repeated upload pipeline fixes (Safari fallback, 500MB limit lift, diagnostic additions). As a trial user, if my first upload fails, I'm gone. (P0)
3. **No pricing/plan page** — I can't tell what this costs, what's free, or what features are behind a paywall. REV-001 mentions $49/mo but there's no pricing UI. (P1)

### Top 2 Delights
1. The onboarding sample estimate is a nice touch — I can see what a finished estimate looks like immediately.
2. 3D floor plan visualization is a "wow moment" that would make me show this to my team.

### Blocker That Stops Adoption
If upload fails on my first real document, I won't try again. First-upload reliability must be 99%+.

### Evidence
- `src/lib/onboarding.ts` — single sample only, no follow-up flow
- Multiple upload fix commits: `09f2689`, `5090997`, `b1d6a90`, `6952478`
- No pricing page in routes

---

## Synthesis: Prioritized Backlog Delta

| ID | Title | Priority | Owner | Model | Acceptance Criteria |
|----|-------|----------|-------|-------|-------------------|
| CUST-INT-021 | Drawing access from ITB invite links | P0 | Winnie | sonnet-4-6 | Sub clicking invite token can view/download project drawings; file serving endpoint scoped to invited trades |
| CUST-INT-022 | Bid submission confirmation + amendment flow | P1 | Winnie | sonnet-4-6 | Sub gets confirmation receipt with ID; can amend bid before deadline; GC sees version history |
| CUST-INT-023 | Bid leveling workspace (scope-normalized comparison) | P0 | Winnie | opus-4-6 | Side-by-side sub bids with exclusion tracking, scope normalization, qualification notes; replaces Excel leveling |
| CUST-INT-024 | Low-confidence item resolution queue | P0 | Rosie | sonnet-4-6 | Extraction produces ordered review queue; estimator resolves items inline; estimate confidence updates in real-time |
| CUST-INT-025 | Cost provenance / audit trail per line item | P0 | Macklemore | sonnet-4-6 | Every line item stores source (cost DB entry ID, regional multiplier, historical ref); viewable in UI; exportable for bid defense |
| CUST-INT-026 | Real-time margin control layer | P0 | Winnie | opus-4-6 | Set target margin per project/trade; live margin bar updates as items change; alert when below threshold |
| CUST-INT-027 | Post-onboarding activation flow | P0 | Winnie | sonnet-4-6 | After sample deletion: wizard with "Upload Plans", "Use Template", "Import from CSV" paths; tracks first-value completion |
| CUST-INT-028 | Upload reliability hardening to 99%+ | P0 | Macklemore | sonnet-4-6 | Automated reliability test suite passes 100/100 uploads across browsers; Safari/mobile verified; error recovery with retry |
| CUST-INT-029 | Constructability rules engine | P1 | Lenny | sonnet-4-6 | Flag impossible sequences, utility conflicts, clearance issues from estimate + 3D data; warnings surfaced pre-export |
| CUST-INT-030 | Pricing page + plan tiers | P1 | Winnie | sonnet-4-6 | Public /pricing page with tier comparison; Stripe checkout integrated; free tier limits enforced |

---

## Priority Reprioritization Recommendations
- **CORE-009 (Bid Leveling)** should be upgraded from P2 → P0. GC PMs won't adopt without it.
- **AGENT-009 (Live Cost Index)** should be upgraded from P3 → P1. CFO/lender credibility depends on it.
- **CORE-008 (Cost DB Expansion)** stays P1 but should be in the next sprint — 130 items is a demo limitation.

---

## DID / NEXT / NEED

**DID:**
- Ran 6 structured customer interview perspectives against current BidCraft state
- Identified 18 pains, 12 delights, 6 adoption blockers
- Generated 10 new prioritized backlog items (CUST-INT-021 through CUST-INT-030)
- Recommended 2 priority upgrades (CORE-009 P2→P0, AGENT-009 P3→P1)

**NEXT:**
- Pass 2 verification: validate CUST-INT-021–030 against actual codebase state
- Wire new items into BACKLOG.md
- Schedule council review for priority reprioritization

**NEED:**
- Nothing blocking — all evidence gathered from available sources
