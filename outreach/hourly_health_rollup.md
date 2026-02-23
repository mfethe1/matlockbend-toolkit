# Hourly Outreach Health Rollup
- Generated: 2026-02-23T01:30:47.090652+00:00
- Status: FAIL
- Outreach health: AT_RISK
- Pipeline risk: HIGH
- Follow-ups due: 5
- Reply rate: 0.0
- Trend: flat
- High-risk ratio: 1.0
- Alert count: 3
- Top alert severity: high
- Escalate: True
- Escalation reason: Sustained high risk + backlog >=5 for 3+ runs
- memU auth ok: False
- Ops score: 0 (RED)
- Ops score trend: flat (delta=0.0)

## Step Results
- ✅ `python3 outreach/pipeline_health_snapshot.py`
- ✅ `python3 outreach/conversion_metrics.py`
- ✅ `python3 outreach/growth_kpi_dashboard.py`
- ✅ `python3 outreach/followup_execution_queue.py`
- ✅ `python3 outreach/append_kpi_history.py`
- ✅ `python3 outreach/kpi_trend_report.py`
- ✅ `python3 outreach/health_alerts.py`
- ✅ `python3 outreach/alert_escalation_check.py`
- ❌ `python3 tools/memu_auth_diagnostics.py`
- ✅ `python3 outreach/ops_scorecard.py`
- ✅ `python3 outreach/append_ops_score_history.py`
- ✅ `python3 outreach/ops_score_trend.py`
