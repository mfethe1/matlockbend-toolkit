# AgenticEdge — Product Brief
**Owner:** Protelynx | **Created:** 2026-03-05 | **Status:** Active Sprint

---

## Vision
A fully automated, continuously updated digital content and knowledge product company focused on Agentic AI Systems — delivered as gated research reports, a living educational resource, a weekly digest, and an audio podcast package.

This is NOT a free resource. Every deliverable is a monetized product.

---

## The Problem We're Solving (User POV)
- AI is moving faster than anyone can keep up with
- Best content is buried in YouTube, Twitter threads, Discord — not indexed or digestible
- No single source tracks the agentic AI space with empirical rigor and real implementation use cases
- Practitioners have no structured learning path and no way to stay current without spending hours daily

---

## Product Suite

### 1. Research Reports (PDF, Gated)
- Deep-dive analysis on agentic frameworks, architectures, tooling, and use cases
- Branded with Protelynx letterhead, logo, executive summary, methodology, citations
- Each report: 20-40 pages, heavily cited, time-stamped sources, recency-weighted
- Pricing: $49-$149/report (individual) | $299/quarter (bundle) | $999/year (all-access)

### 2. Living Educational Resource ("The Agentic Systems Handbook")
- Continuously updated non-fiction book, modular by chapter/topic
- Versioned (v1.0, v1.1…) with change logs per update
- Organized: Foundations → Architectures → Tooling → Use Cases → Future Directions
- PDF + web-readable format
- Pricing: $199 one-time (lifetime updates) | $99/year (subscription with priority updates)

### 3. Weekly Digest (Email + PDF)
- Curated agentic AI developments from past 7 days
- Sources: arXiv, GitHub releases, YouTube, major AI labs, practitioner communities
- Recency scoring: news from last 7 days = 1.0x weight; 7-30 days = 0.6x; 30-90 days = 0.3x
- Format: Top 5 developments, 1 deep-dive, 3 implementation tips, upcoming events
- Pricing: $29/month | $249/year | Free preview (1 issue)

### 4. Audio Package (AudioPod Podcast)
- Same content as digest and reports, recorded as professional podcast episodes
- Weekly episode (~30 min): digest summary + 1 interview or deep-dive
- Bonus: report audio summaries (~10-15 min each) for paid subscribers
- Pricing: $19/month | $179/year (bundled with digest = $39/month)

---

## Quality Standards (Non-Negotiable)
1. **Every claim is cited** — academic paper, GitHub repo, official docs, or primary source
2. **All sources are time-stamped** — publication date visible on every citation
3. **Recency weighting applied** — newer sources get higher weight in conclusions
4. **Real implementation use cases** — no theory without working example or case study
5. **Multiple research rounds** — minimum 2 independent research passes per topic
6. **User interview validation** — quarterly surveys + 1:1 interviews to shape content priorities

---

## User Interview Framework (Pre-Launch)
Run 10-15 interviews before first paid product ships.

**Screener criteria:**
- Actively building or evaluating agentic AI systems
- Company size: 5-500 employees (SMB and startup focus initially)
- Role: engineer, founder, CTO, ML lead, product manager

**Interview questions (5-7 core):**
1. What's your biggest pain point staying current on agentic AI?
2. Where do you currently go for agentic AI information? (YouTube, Twitter, Discord, papers?)
3. What would make you pay for a curated resource vs. just reading for free?
4. What format do you prefer — written, audio, or video?
5. What topics do you most want covered? (multi-agent orchestration, security, evaluation, tooling, use cases?)
6. What price point feels fair for a monthly digest? A comprehensive report?
7. Would you pay more for guaranteed freshness (updated within 24h of major releases)?

**Output:** Prioritized topic list + pricing validation + format preferences → feed directly into content roadmap

---

## Tech Architecture (Automated Pipeline)

```
[Sources] → [Collector] → [Research Agent] → [Quality Gate] → [Formatter] → [Publisher]
     ↑                                                                              |
     └────────────────── [Analytics Feedback Loop] ←──────────────────────────────┘
```

### Source Collection (Rosie)
- arXiv: agentic systems, multi-agent, LLM orchestration papers
- GitHub: trending repos tagged with agent/orchestration/LLM
- YouTube: channels covering AI engineering (auto-transcribe + summarize)
- Twitter/X: curated list of AI practitioners and labs
- Discord/HN: community intelligence scraping
- Recency filter: primary focus on last 30 days; archive for 30-90 days

### Research & Writing Pipeline (Rosie + sub-agents)
- Automated daily collector jobs (cron)
- Weekly synthesis pass: aggregate → dedupe → rank by recency × relevance
- Report generation: structured outline → section drafts → citation pass → editorial review
- Minimum research rounds: 2 per topic

### Quality Gate (Lenny)
- Citation validator: every claim linked to source
- Recency score calculator: assign weight to each source
- Fact-check pass: cross-reference key claims across 2+ sources
- Grammar/style pass: Protelynx brand voice
- Format validator: letterhead present, logo correct, metadata complete

### Formatting & Production (Lenny + Macklemore)
- PDF generation with Protelynx letterhead + logo
- AudioPod push: send formatted script to AudioPod API → publish
- Digest email: format + send via configured email provider
- Web: push gated preview to protelynx-products page

### Payment Gating (Macklemore)
- Reports: Stripe checkout per product + bundle
- Handbook: Stripe one-time or subscription
- Digest: Stripe recurring
- Audio: Stripe recurring (bundled options)
- Auth: JWT-gated download links (expire after 24h)

### Analytics (Winnie + Macklemore)
- GA4: track report page views, checkout initiations, conversions, audio plays
- Heatmaps: track scroll depth on product pages
- Weekly analytics digest: what's getting clicks, what converts, what's being ignored
- Monthly content priority update: reallocate research effort based on engagement data

---

## Website Changes Required
1. **Remove reports from main free access** — move to gated product store
2. **Add /research store page** — product grid with pricing
3. **Report preview pages** — executive summary + table of contents visible; full PDF gated
4. **Digest signup page** — free first issue opt-in → convert to paid
5. **Audio package page** — podcast player (embedded) + subscription CTA
6. **GA4 tracking** — events on: page view, scroll depth, CTA click, checkout start, purchase complete
7. **Letterhead/PDF download flow** — Stripe → JWT → download link

---

## Skill: agentic-digest (Weekly Automation)
A new OpenClaw skill that runs the full weekly digest pipeline:
1. Collect: pull arXiv, GitHub, YouTube transcripts from past 7 days
2. Synthesize: rank by recency × relevance, dedupe
3. Draft: generate digest in structured format
4. Quality gate: citation check, recency score, style pass
5. Format: PDF with letterhead + email HTML version
6. AudioPod: generate podcast script + push to AudioPod API
7. Publish: update website, send email to subscribers
8. Analytics: log what was published for tracking

Runs: Every Sunday at 6 AM ET (digest sent Monday morning)

---

## Revenue Model
| Product | Price | Year 1 Target | Customers Needed |
|---------|-------|---------------|-----------------|
| Research Reports | $49-149 | $24,000 | 200-500 |
| Handbook | $199 one-time / $99/yr | $15,000 | 75-150 |
| Weekly Digest | $29/mo | $42,000 | ~120 subscribers |
| Audio Package | $39/mo bundle | $28,000 | ~60 subscribers |
| **Total Target** | | **$109,000** | |

---

## Execution Phases

### Phase 1 (Week 1-2): Foundation
- [ ] User interview design + recruit 10 participants
- [ ] Letterhead + brand template created
- [ ] Existing research reports (agentic-framework-competitive-landscape) → formatted PDF
- [ ] Website: gated product page scaffolded
- [ ] GA4 events wired
- [ ] Skill file: agentic-digest v0.1

### Phase 2 (Week 3-4): First Products
- [ ] 3 research reports formatted, cited, quality-gated, priced
- [ ] Handbook outline + Chapter 1 complete
- [ ] Digest v1.0 launched (free preview → paid)
- [ ] Stripe checkout live
- [ ] AudioPod integration: first podcast episode

### Phase 3 (Month 2+): Automation + Scale
- [ ] Full weekly digest automation running
- [ ] YouTube transcript pipeline running
- [ ] Analytics feedback loop active
- [ ] Content roadmap updated monthly from engagement data
- [ ] User interviews → content priority update
- [ ] 10+ reports in catalog

---

## Agent Ownership
| Area | Owner | Support |
|------|-------|---------|
| Research sourcing + synthesis | Rosie | Lenny (QA) |
| Product/marketing/pricing | Winnie | Rosie (market intel) |
| Backend/payments/AudioPod | Macklemore | Lenny (testing) |
| QA/formatting/skill | Lenny | Macklemore (infra) |
| Analytics interpretation | Winnie | Rosie |

---

## Definition of Done (Phase 1)
- [ ] 1 fully formatted, gated research report live and purchasable
- [ ] GA4 tracking confirmed working (test event visible in dashboard)
- [ ] agentic-digest skill created and documented
- [ ] User interview guide written and outreach sent to 10 candidates
- [ ] Letterhead + logo template finalized
- [ ] Website: /research page live with product grid
