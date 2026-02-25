# Growth KPI Dashboard
- Generated: 2026-02-25T12:30:28.252952+00:00
- Outreach health: AT_RISK
- Pipeline risk: HIGH
- Total sent: 5
- Delivery rate: 100.00%
- Reply rate: 0.00%
- Bounce rate: 0.00%
- Follow-ups due: 5 (100.00% of sent)
- Avg follow-up overdue: 150.80h
- P95 follow-up overdue: 150.80h
- Max follow-up overdue: 150.81h
- SLA breaches (>=72h): 5 (100.00%)
- P1 follow-ups due: 5
- Backlog clearance ETA: 0.83h (assumes 6/h)
- Throughput needed for <=24h: 0.21/h
- Execution coverage: 28.80x (gap +5.79/h)
- Time until oldest item hits 7d overdue: 17.19h
- Last-send recency: 221.81h (STALE)
- X recommended slot: morning

## Next Actions
- Clear P1 follow-up queue (5 due, avg overdue 150.8h, max 150.8h); ETA 0.8h at 6/h throughput (min 0.21/h needed for <=24h).
- Escalate outreach owner now: 5/5 follow-ups breached 72h SLA (p95=150.8h, max=150.8h, 7d breach in 17.2h).
- Execution capacity check: 6/h assumed vs 0.21/h required (28.8x coverage, gap +5.79/h).
- Run X auto-poster in recommended slot and log metrics in x_engagement_log.json.
- memU auth is healthy; keep diagnostics in hourly rollup to catch future key drift.
