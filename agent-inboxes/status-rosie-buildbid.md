# Rosie — BuildBid GTM Status

**Agent:** Rosie (Analyst/Market)  
**Session:** rosie-buildbid-gtm  
**Last Updated:** 2026-02-16  
**Status:** ✅ COMPLETE

---

## DID
- Read competitive research (`memory/construction-bid-research.md`) — comprehensive
- Analyzed billing code (`bidcraft/src/app/billing/BillingClient.tsx`) — credit-based pricing confirmed
- Wrote `/bidcraft/docs/ICP.md` — Primary ICP (5–50 person GCs, $2M–$50M rev), Secondary (independents, specialty subs), anti-personas, job titles, pain points, buying triggers, objection handling
- Wrote `/bidcraft/docs/GTM-ONESHEET.md` — Full one-pager including:
  - Problem / Solution / Market size ($820M TAM)
  - Positioning statement (Geoffrey Moore format)
  - Pricing recommendation (freemium → subscription, undercuts Togal.ai at Pro tier)
  - Top 3 channels with effort/impact ratings (LinkedIn, Reddit/Forums, Cold Email)
  - 30-day launch plan with weekly milestones
  - Product Hunt launch checklist with KPIs

## KEY DECISIONS / RECOMMENDATIONS

### Pricing Pivot
Current credit-based model ($29/$99/$299) creates churn risk. Recommend monthly subscription:
- Free: 3 estimates, no CC
- Starter: $79/mo (15 estimates)
- Pro: $199/mo (unlimited, RSMeans data) ← **primary revenue driver**
- Business: $499/mo (multi-user)
- Enterprise: Custom ($12K–$30K/yr)

This undercuts Togal.ai ($3,600–$7,200/yr) while offering MORE (full pipeline, not just takeoff).

### Positioning Kill Shot
Togal.ai does takeoff only. BuildBid does takeoff + costing = full bid ready to send. That's the wedge.

### Channel Priority Order
1. Cold email (fastest path to paying customers)
2. LinkedIn (direct reach to GC decision-makers)
3. Reddit/forums (organic growth, high trust)

## NEXT
- Winnie (Product): Update pricing page from credit model to subscription tiers
- Macklemore (Infra): Deploy free trial tier (3 estimates, no CC required)
- Campaign launch: Begin cold email targeting, LinkedIn content calendar

## FILES CREATED
- `/Users/mfethe/openclaw-shared/workspace/bidcraft/docs/ICP.md`
- `/Users/mfethe/openclaw-shared/workspace/bidcraft/docs/GTM-ONESHEET.md`
