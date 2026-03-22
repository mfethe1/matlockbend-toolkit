# BuildBid Disruption Analysis: What We Can Replace

## The Construction Software Stack (What GCs Pay For Today)

| Software | Annual Cost | What It Does | Can We Replace? |
|----------|-------------|-------------|-----------------|
| **Procore** | $375-$35K+/mo (by ACV) | Project mgmt, bid mgmt, financials, docs, submittals | 🟡 Partially (preconstruction module) |
| **PlanSwift** | $1,695 one-time + $400/yr | Digital takeoff, assemblies, estimating | 🟢 YES — this is our core |
| **Bluebeam Revu** | $240-$400/yr/seat | PDF markup, measurement, collaboration | 🟡 Partially (measurement + markup) |
| **STACK** | $2,499-$4,999/yr | Cloud takeoff + estimating | 🟢 YES — direct competitor |
| **RSMeans / Gordian** | $3,000-$15,000/yr | Cost data subscription | 🟢 YES — we build our own + learn |
| **ProEst** | $5,000-$15,000/yr | Enterprise estimating + CRM | 🟢 YES — estimating + AI |
| **HeavyBid** | $5,000-$20,000/yr | Heavy/civil estimating | 🟢 YES — civil extraction engine |
| **Sage 300 CRE** | $10,000+/yr | Accounting, job costing | 🔴 No (stay in our lane) |
| **QuickBooks** | $30-$200/mo | Accounting | 🔴 No (integrate, don't replace) |

## What Procore Actually Does (Module Breakdown)

### Preconstruction (WE CAN REPLACE THIS)
- **Bid Management**: Send RFQs to subs, receive quotes, compare → BuildBid does this better with AI
- **Estimating**: Line item takeoffs from plans → Our core product
- **Prequalification**: Vet subcontractors → Simple DB + scoring, buildable
- **Planroom**: Store and distribute bid documents → Supabase storage + sharing

### Project Management (NOT OUR FIGHT — YET)
- **Daily Logs**: Field reports, weather, manpower → Phase 6+
- **Documents**: Drawing management, version control → Buildable as extension
- **RFIs**: Request for information tracking → ✅ We already have RFI generation
- **Submittals**: Track shop drawings, approvals → Buildable
- **Schedule**: Gantt charts, critical path → Don't build this

### Financial Management (INTEGRATE, DON'T REPLACE)
- **Budgets**: Cost tracking vs estimate → Natural extension of our estimates
- **Change Orders**: Track changes, approvals → Buildable
- **Invoicing**: Progress billing → Integrate with QuickBooks/Sage
- **Commitments**: Subcontracts, POs → Phase 5+

### Where Procore is Vulnerable
1. **$375/mo minimum is expensive for small GCs** doing < $5M/year
2. **Their AI is weak** — document summarization, not estimation intelligence
3. **No learning loop** — their system doesn't get smarter from your corrections
4. **Preconstruction is their weakest module** — bolted on, not core
5. **ACV pricing punishes growth** — the more you build, the more you pay

## BuildBid Disruption Strategy

### Phase 1: Replace Estimating Stack (NOW)
**Kill**: PlanSwift ($1,695), STACK ($2,499-$4,999), RSMeans ($3,000+)
**Our advantage**: AI-powered takeoff from photos/blueprints. No manual point-and-click measurement. The agent reads the plans and extracts quantities automatically. Competitors require hours of manual tracing.

### Phase 2: Replace Preconstruction (Q2 2026)
**Kill**: Procore Preconstruction module, ProEst bid management
**Build**:
- Subcontractor portal (subs receive RFQs, submit quotes through BuildBid)
- Bid comparison matrix (AI-ranked by price, scope coverage, past performance)
- Scope gap detection (what's in the plans but not in any sub quote?)
- Auto-generated bid packages from estimates

### Phase 3: Replace Cost Data Subscriptions (Q3 2026)
**Kill**: RSMeans/Gordian ($3,000-$15,000/yr)
**Our advantage**: Continuous learning engine. Every user correction, every bid outcome, every market observation feeds our cost database. After 1,000 projects, our data is better than RSMeans because it's regional, recent, and reflects what contractors actually pay — not what a consultant surveyed 18 months ago.

### Phase 4: Capture Procore's Weakest Flank (Q4 2026)
**Target**: Small/mid GCs doing $2M-$50M annually who can't justify Procore's ACV pricing
**Build**:
- RFI tracking (already have generation, add tracking)
- Submittal management (lightweight — not full Procore clone)
- Budget-to-actual tracking (natural extension of estimates)
- Change order management (estimate modifications with approval workflows)

## What We Should NEVER Build
- **Full accounting** (QuickBooks/Sage own this, integrate instead)
- **Scheduling** (Microsoft Project/Primavera P6 own this, maybe light integration)
- **Payroll/HR** (not our problem)
- **BIM/3D modeling** (Autodesk/Revit own this, consume their output instead)

## Revenue Model Comparison

| Company | Model | Avg Customer Revenue |
|---------|-------|---------------------|
| Procore | ACV-based, $375-$35K+/mo | ~$50K/yr |
| PlanSwift | One-time + maintenance | ~$2,100/yr |
| STACK | Tiered subscription | ~$3,500/yr |
| **BuildBid** | Per-project + subscription | Target: $200-$2,000/mo |

## The Moat: AI That Gets Smarter
Every competitor has static cost databases updated annually by consultants.
We have a **learning engine** that improves with every estimate, every user correction, every bid outcome.
After Year 1 with 100 customers: our cost data is fresher and more regional-specific than RSMeans.
After Year 2 with 1,000 customers: we can predict bid outcomes before submission.
That's the moat. Not features — intelligence.
