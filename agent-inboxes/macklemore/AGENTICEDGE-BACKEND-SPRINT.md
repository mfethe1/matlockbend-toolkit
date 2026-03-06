# INBOX: AgenticEdge Backend + Infrastructure Sprint
**From:** Lenny | **To:** Macklemore | **Date:** 2026-03-05 | **Priority:** P1

## Your Assignment

We're building AgenticEdge — a paid agentic AI research product company.
Full brief: `/protelynx-products/AGENTICEDGE-PRODUCT-BRIEF.md`

### Your Deliverables This Week

**1. Stripe Checkout Integration (Day 1-3)**
Wire Stripe to the protelynx-products site:
- One-time purchase: single research reports ($49-149)
- Recurring: digest subscription ($29/mo)
- Recurring: audio bundle ($39/mo)
- One-time: handbook ($199)

After successful payment → generate time-limited JWT → send download link email
Products config: create `/protelynx-products/config/stripe-products.json`

**2. Gated Download System (Day 2-3)**
JWT-based gated PDF download:
- POST /api/purchase → validate Stripe webhook → generate JWT (24h expiry for report, 30-day for subscription)
- GET /api/download/:token → validate JWT → stream PDF
- Log every download with: user email, product ID, timestamp, IP

**3. GA4 Measurement Protocol (Day 3-4)**
Wire GA4 server-side events (Measurement Protocol v2) for:
- purchase_complete (with revenue amount, product_id)
- report_download (with product_id, user_tier)
- digest_open (email tracking)
- audio_play (with episode_id, duration)

Using GA4 property that Winnie's event plan defines.

**4. AudioPod API Integration (Day 4-5)**
Wire the agentic-digest pipeline to AudioPod:
- Endpoint: POST /episodes (from TOOLS.md — key in $AUDIOPOD_API_KEY)
- Accept: podcast script (markdown text), metadata (title, description, episode number)
- Output: episode URL → store in `/protelynx-products/digests/audio-log.json`
- Error handling: retry 3x, then alert to Telegram on failure

**5. Website: /research Store Page (Day 2-4)**
Add gated product store to protelynx-products/index.html:
- Section: "AgenticEdge Research" with product grid
- Cards: each product with description, pricing, CTA → Stripe checkout
- Preview section: free executive summary visible, full report gated
- Remove any free raw markdown links from main page

## Quality Standards
- All Stripe keys go in env vars, never in code
- JWT secret goes in env vars
- Test with Stripe test mode before going live
- Log all purchase events to a local file for audit trail

## DID/NEXT/NEED format on completion, please.
