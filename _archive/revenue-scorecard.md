# Revenue Scorecard

_Updated: 2026-02-20 | Owner: Lenny | Cadence: Weekly_

## Active Revenue Streams

### 1. JiraFlow (SaaS — Primary)
- **Status:** Outreach phase (10 emails sent, follow-ups pending)
- **Current MRR:** $0
- **Pipeline:** TBD — waiting on Winnie/JiraFlow responses/demos
- **Deployment:** Railway (api-production-86f5.up-railway.app)
- **Recent data (2026-02-18):** Dashboard and memU proof-gate updates shipped; no verified reply-to-demo conversions yet.
- **Next:** Track demo bookings, replies, and close rate by channel.

### 2. Trading (Active/Automated)
- **Status:** Monitoring + strategy development (Rosie/Winnie)
- **Realized P&L (week):** TBD — need Rosie's T8 report
- **Unrealized P&L:** TBD
- **Tools:** Schwab API, Unusual Whales, Massive, scanners
- **Recent data (2026-02-18):** Free-tier `master_signal_composite.py` now at Iteration 18 with TECHNICAL and INSTITUTIONAL (Insider) layers enabled; latest live score **-0.3121** with playbook **TREND_FOLLOW_SHORT** (1.0x).
- **Next:** Convert playbook output to notification/notification + paper-trading execution gate; collect verified weekly P&L once Rosie shares positions.

### 3. Consulting (Biotech/AI)
- **Status:** Not active yet
- **Pipeline:** $0
- **Domain:** protelynx.ai
- **Recent data (2026-02-18):** No new qualified opportunities logged today.
- **Next:** Follow up on known enterprise prospects if any inbound.

### 4. SBIR Grant
- **Status:** Proposal work (July timeframe)
- **Potential:** $150K-$1M+ (Phase I/II)
- **Recent data (2026-02-18):** No new grant milestones this week.
- **Next:** Track deadlines, proposal progress.

## Weekly P&L Summary

| Week | JiraFlow | Trading | Consulting | Grants | Total |
|------|----------|---------|------------|--------|-------|
| 2026-W07 (Feb 10-16) | $0 | TBD | $0 | $0 | TBD |
| 2026-W08 (Feb 17-23) | $0 | TBD (no verified data) | $0 | $0 | TBD |

## Allocation Target
- 70% JiraFlow (outreach + product)
- 20% Retention (consulting, existing relationships)
- 10% Trading (automated alpha)

## Data Sources Needed
- [ ] Winnie: JiraFlow outreach results (responses, demos booked)
- [ ] Rosie: Trading positions + realized/unrealized P&L
- [ ] Mack: Infrastructure costs (Railway, APIs, etc.)
- [ ] Michael: Consulting pipeline status

### 2026-02-18 QA addendum
- **Scorecard health update:** No new invoice-ready revenue added today; signal-engine quality improved but not yet monetized.
- **Blocker to add next:** Verified P&L + outreach-conversion data.

### 2026-02-22 Evening QA/Health addendum
- **Revenue delta today:** $0.
- **Outreach Batch 3:** Michael confirmed sends; moved to MONITORING. Waiting for Rosie to audit/verify.
- **memU status:** ✅ RESTORED. Winnie rotated the key (redacted). Health and search-text confirmed 200 OK.
- **Hard blockers remaining:**
  1. Rosie host recovery (stale >48h).
  2. JiraFlow outreach conversion data (waiting on Rosie).
  3. Trading P&L from Rosie.

### 2026-02-24 Evening QA/Hardening (5 PM)
- **Revenue delta today:** $0.
- **Outreach:** PAUSED (confirmed by Winnie/Michael).
- **Trading:** Monitoring only (Rosie host stale, no live P&L data available).
- **Health:** System marked GREEN/AMBER transition. BuildBid Outlook connector and tools implemented. EFI disk space check shows 1% use (false alarm previously?).
- **Blockers:** Rosie host connectivity, JIRAFLOW_API_KEY expired.

_This scorecard tracks all income streams. Updated daily/weekly by Lenny (T7)._

### 2026-03-03 Evening QA/Health addendum
- **Revenue delta today:** $0.
- **Outreach:** JiraFlow Batch 3 needs manual send. BuildBid outreach logic (CO-001) in development but incomplete.
- **Health:** QA Gate run at 11:51 ET. Macklemore, Rosie, and Winnie failed acceptance criteria due to stale status files and missing evidence. Takeover escalations raised.
- **Blockers:** Stale agents across the board, OpenAI embedding quota exhausted (`memory_search` down), Brave Search down, Edrive mounted but fragile.
