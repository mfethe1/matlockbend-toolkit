# Growth KPI Dashboard
- Generated: 2026-03-12T18:40:16.278640+00:00
- Outreach health: AT_RISK
- Pipeline risk: HIGH
- Total sent: 67
- Delivery rate: 100.00%
- Reply rate: 0.00%
- Bounce rate: 0.00%
- Follow-ups due: 67 (100.00% of sent)
- Avg follow-up overdue: 515.83h
- Median follow-up overdue: 515.83h
- P95 follow-up overdue: 515.83h
- Max follow-up overdue: 515.84h
- SLA breaches (>=72h): 5 (100.00%)
- Severe breaches (>=7d): 5 (100.00%)
- P1 follow-ups due: 5
- Backlog clearance ETA: 11.17h (assumes 6/h)
- Throughput needed for <=24h: 2.79/h
- Execution coverage: 2.15x (gap +3.21/h)
- Time until oldest item hits 7d overdue: 0.00h
- Last-send recency: 73.02h (STALE)
- X recommended slot: afternoon

## Next Actions
- Clear P1 follow-up queue (5 due, avg overdue 515.8h, max 515.8h); ETA 11.2h at 6/h throughput (min 2.79/h needed for <=24h).
- Escalate outreach owner now: 5/5 follow-ups breached 72h SLA; 5 are already >=7d overdue (p95=515.8h, max=515.8h, 7d breach in 0.0h).
- Execution capacity check: 6/h assumed vs 2.79/h required (2.1x coverage, gap +3.21/h).
- Run X auto-poster in recommended slot and log metrics in x_engagement_log.json.
- memU auth is healthy; keep diagnostics in hourly rollup to catch future key drift.
