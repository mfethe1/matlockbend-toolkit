#!/usr/bin/env python3
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import json

BASE_DIR = Path(__file__).resolve().parent
ROLLUP = BASE_DIR / 'hourly_health_rollup.json'
ALERTS = BASE_DIR / 'health_alerts.json'
TREND = BASE_DIR / 'kpi_trend_report.json'
FOLLOWUP = BASE_DIR / 'followup_schedule_snapshot.json'
OUT = BASE_DIR / 'ops_scorecard.json'
OUT_MD = BASE_DIR / 'ops_scorecard.md'


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def main() -> None:
    r = json.loads(ROLLUP.read_text()) if ROLLUP.exists() else {}
    a = json.loads(ALERTS.read_text()) if ALERTS.exists() else {}
    t = json.loads(TREND.read_text()) if TREND.exists() else {}
    f = json.loads(FOLLOWUP.read_text()) if FOLLOWUP.exists() else {}

    s = r.get('summary', {})
    followups_due = float(s.get('followups_due') or 0)
    reply_rate = float(s.get('reply_rate') or 0.0)
    high_risk_ratio = float(s.get('high_risk_ratio') or 0.0)
    alert_count = float(a.get('count') or 0)
    send_recency_hours = float(f.get('send_recency_hours') or 0.0)
    send_drought_days = float(f.get('send_drought_days') or (send_recency_hours / 24.0 if send_recency_hours > 0 else 0.0))
    required_followups_per_hour = float(f.get('required_followups_per_hour_24h_clear') or 0.0)
    required_followups_per_hour_weighted = float(f.get('required_followups_per_hour_weighted_24h_clear') or 0.0)
    required_followups_per_hour_weighted_48h = float(f.get('required_followups_per_hour_weighted_48h_clear') or 0.0)
    overdue_load_days = float(f.get('overdue_load_days') or 0.0)
    followup_sla_breach_rate = float(f.get('followup_sla_breach_rate') or 0.0)
    median_overdue_days = float(f.get('median_overdue_days') or 0.0)
    sends_last_6h = float(f.get('sends_last_6h') or 0.0)
    sends_last_12h = float(f.get('sends_last_12h') or 0.0)
    sends_last_24h = float(f.get('sends_last_24h') or 0.0)
    sends_prev_24h = float(f.get('sends_prev_24h') or 0.0)
    send_velocity_delta_24h = float(f.get('send_velocity_delta_24h') or 0.0)
    send_velocity_ratio_24h = float(f.get('send_velocity_ratio_24h') or 0.0)
    send_cadence_gap_max_hours_7d = float(f.get('send_cadence_gap_max_hours_7d') or 0.0)
    required_sends_next_24h_48h_clear = float(f.get('required_sends_next_24h_48h_clear') or 0.0)
    required_sends_next_12h_48h_clear = float(f.get('required_sends_next_12h_48h_clear') or 0.0)
    required_sends_next_6h_48h_clear = float(f.get('required_sends_next_6h_48h_clear') or 0.0)
    capacity_gap_sends_next_24h = float(f.get('capacity_gap_sends_next_24h') or 0.0)
    capacity_gap_sends_next_12h = float(f.get('capacity_gap_sends_next_12h') or 0.0)
    capacity_gap_sends_next_6h = float(f.get('capacity_gap_sends_next_6h') or 0.0)
    capacity_gap_sends_per_day = float(f.get('capacity_gap_sends_per_day') or 0.0)
    capacity_gap_sends_per_day_48h = float(f.get('capacity_gap_sends_per_day_48h') or 0.0)
    clearance_feasibility_48h_raw = f.get('clearance_feasibility_48h')
    clearance_feasibility_48h = float(clearance_feasibility_48h_raw) if clearance_feasibility_48h_raw is not None else 1.0
    recovery_pace_ratio_24h = float(f.get('recovery_pace_ratio_24h') or 1.0)
    recovery_mode = str(f.get('recovery_mode') or 'on_pace').lower()
    seven_day_breached = float(f.get('seven_day_breached') or 0.0)
    seven_day_breach_within_24h = float(f.get('seven_day_breach_within_24h') or 0.0)
    urgency_index = float(f.get('urgency_index') or 0.0)
    send_stall_risk_tier = str(f.get('send_stall_risk_tier') or 'low').lower()

    # 0-100 score (higher is better)
    score = 100.0
    score -= clamp(followups_due * 8.0, 0, 40)      # backlog penalty
    score -= clamp((1.0 - min(reply_rate, 0.1) / 0.1) * 20.0, 0, 20)  # reply rate penalty
    score -= clamp(high_risk_ratio * 25.0, 0, 25)   # sustained risk penalty
    score -= clamp(alert_count * 5.0, 0, 15)        # alert load penalty
    score -= clamp(max(send_recency_hours - 24.0, 0.0) / 48.0 * 10.0, 0, 10)  # stale send cadence
    score -= clamp(max(send_drought_days - 3.0, 0.0) / 7.0 * 6.0, 0, 6)  # long-tail drought pressure beyond stale threshold
    score -= clamp(required_followups_per_hour * 4.0, 0, 8)  # raw follow-up clearance pressure
    score -= clamp(required_followups_per_hour_weighted * 2.0, 0, 10)  # aged backlog pressure
    score -= clamp(required_followups_per_hour_weighted_48h * 2.4, 0, 12)  # 48h weighted clearance pressure
    score -= clamp(min(overdue_load_days, 30.0) / 30.0 * 5.0, 0, 5)  # cumulative overdue load penalty
    score -= clamp(followup_sla_breach_rate * 8.0, 0, 8)  # SLA breach pressure
    score -= clamp(min(median_overdue_days, 14.0) / 14.0 * 6.0, 0, 6)  # median overdue aging
    score -= clamp(capacity_gap_sends_per_day * 1.5, 0, 9)  # throughput deficit to clear queue within 7d
    score -= clamp(capacity_gap_sends_per_day_48h * 0.8, 0, 12)  # acute throughput deficit to clear queue within 48h
    score -= clamp(capacity_gap_sends_next_24h * 2.0, 0, 10)  # immediate 24h execution gap versus 48h-clear plan
    score -= clamp(capacity_gap_sends_next_12h * 2.5, 0, 8)  # mid-term 12h execution gap for earlier intervention before 6h hard stall
    score -= clamp(capacity_gap_sends_next_6h * 3.0, 0, 9)  # near-term 6h execution gap to catch acute stalls sooner
    score -= clamp((1.0 - min(clearance_feasibility_48h, 1.0)) * 10.0, 0, 10)  # feasibility penalty when current pace cannot clear 48h target
    score -= clamp((1.0 - min(recovery_pace_ratio_24h, 1.0)) * 10.0, 0, 10)  # recovery-pace penalty (actual 24h sends vs required 24h sends)
    score -= clamp(seven_day_breached * 2.0, 0, 12)  # hard SLA breach (7d from send)
    score -= clamp(seven_day_breach_within_24h * 1.0, 0, 6)  # imminent hard breach pressure
    score -= clamp(urgency_index / 10.0, 0, 10)  # composite recovery urgency pressure
    stall_tier_penalty = {
        'unknown': 1.0,
        'low': 0.0,
        'elevated': 2.0,
        'high': 4.0,
        'critical': 7.0,
    }.get(send_stall_risk_tier, 0.0)
    recovery_mode_penalty = {
        'on_pace': 0.0,
        'lagging': 2.0,
        'stalled': 5.0,
    }.get(recovery_mode, 0.0)
    score -= stall_tier_penalty  # cadence deterioration tier penalty
    score -= recovery_mode_penalty  # 24h recovery execution mode penalty
    score -= clamp(max(-send_velocity_delta_24h, 0.0) * 2.0, 0, 6)  # penalize worsening day-over-day send velocity
    if sends_prev_24h > 0:
        score -= clamp((1.0 - min(send_velocity_ratio_24h, 1.0)) * 6.0, 0, 6)  # additional penalty when today's pace is below prior 24h
    score -= clamp(max(send_cadence_gap_max_hours_7d - 24.0, 0.0) / 24.0 * 4.0, 0, 8)  # penalize large intra-week send freezes
    if s.get('memu_auth_ok') is False:
        score -= 5.0                                 # memory system degraded

    score = round(clamp(score, 0, 100), 1)
    band = 'GREEN' if score >= 75 else ('YELLOW' if score >= 50 else 'RED')

    payload = {
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'score': score,
        'band': band,
        'inputs': {
            'followups_due': followups_due,
            'reply_rate': reply_rate,
            'high_risk_ratio': high_risk_ratio,
            'alert_count': alert_count,
            'send_recency_hours': send_recency_hours,
            'send_drought_days': send_drought_days,
            'required_followups_per_hour_24h_clear': required_followups_per_hour,
            'required_followups_per_hour_weighted_24h_clear': required_followups_per_hour_weighted,
            'required_followups_per_hour_weighted_48h_clear': required_followups_per_hour_weighted_48h,
            'overdue_load_days': overdue_load_days,
            'followup_sla_breach_rate': followup_sla_breach_rate,
            'median_overdue_days': median_overdue_days,
            'sends_last_6h': sends_last_6h,
            'sends_last_12h': sends_last_12h,
            'sends_last_24h': sends_last_24h,
            'sends_prev_24h': sends_prev_24h,
            'send_velocity_delta_24h': send_velocity_delta_24h,
            'send_velocity_ratio_24h': send_velocity_ratio_24h,
            'send_cadence_gap_max_hours_7d': send_cadence_gap_max_hours_7d,
            'required_sends_next_24h_48h_clear': required_sends_next_24h_48h_clear,
            'required_sends_next_12h_48h_clear': required_sends_next_12h_48h_clear,
            'required_sends_next_6h_48h_clear': required_sends_next_6h_48h_clear,
            'capacity_gap_sends_next_24h': capacity_gap_sends_next_24h,
            'capacity_gap_sends_next_12h': capacity_gap_sends_next_12h,
            'capacity_gap_sends_next_6h': capacity_gap_sends_next_6h,
            'capacity_gap_sends_per_day': capacity_gap_sends_per_day,
            'capacity_gap_sends_per_day_48h': capacity_gap_sends_per_day_48h,
            'clearance_feasibility_48h': clearance_feasibility_48h,
            'recovery_pace_ratio_24h': recovery_pace_ratio_24h,
            'recovery_mode': recovery_mode,
            'seven_day_breached': seven_day_breached,
            'seven_day_breach_within_24h': seven_day_breach_within_24h,
            'urgency_index': urgency_index,
            'send_stall_risk_tier': send_stall_risk_tier,
            'memu_auth_ok': s.get('memu_auth_ok'),
            'trend': t.get('trend'),
        },
    }
    OUT.write_text(json.dumps(payload, indent=2))

    md = [
        '# Outreach Ops Scorecard',
        f"- Generated: {payload['generated_at']}",
        f"- Score: {score}/100 ({band})",
        f"- Inputs: followups_due={followups_due}, reply_rate={reply_rate:.2%}, high_risk_ratio={high_risk_ratio:.2%}, alerts={int(alert_count)}, send_recency_hours={send_recency_hours:.2f}, send_drought_days={send_drought_days:.2f}, required_followups_per_hour={required_followups_per_hour:.2f}, weighted_required_followups_per_hour={required_followups_per_hour_weighted:.2f}, weighted_required_followups_per_hour_48h={required_followups_per_hour_weighted_48h:.2f}, overdue_load_days={overdue_load_days:.2f}, followup_sla_breach_rate={followup_sla_breach_rate:.2%}, median_overdue_days={median_overdue_days:.2f}, sends_last_6h={sends_last_6h:.0f}, sends_last_12h={sends_last_12h:.0f}, sends_last_24h={sends_last_24h:.0f}, sends_prev_24h={sends_prev_24h:.0f}, send_velocity_delta_24h={send_velocity_delta_24h:.0f}, send_velocity_ratio_24h={send_velocity_ratio_24h:.3f}, send_cadence_gap_max_hours_7d={send_cadence_gap_max_hours_7d:.2f}, required_sends_next_6h_48h_clear={required_sends_next_6h_48h_clear:.0f}, required_sends_next_12h_48h_clear={required_sends_next_12h_48h_clear:.0f}, required_sends_next_24h_48h_clear={required_sends_next_24h_48h_clear:.0f}, capacity_gap_sends_next_6h={capacity_gap_sends_next_6h:.0f}, capacity_gap_sends_next_12h={capacity_gap_sends_next_12h:.0f}, capacity_gap_sends_next_24h={capacity_gap_sends_next_24h:.0f}, capacity_gap_sends_per_day={capacity_gap_sends_per_day:.2f}, capacity_gap_sends_per_day_48h={capacity_gap_sends_per_day_48h:.2f}, clearance_feasibility_48h={clearance_feasibility_48h:.3f}, recovery_pace_ratio_24h={recovery_pace_ratio_24h:.3f}, recovery_mode={recovery_mode}, seven_day_breached={seven_day_breached:.0f}, seven_day_breach_within_24h={seven_day_breach_within_24h:.0f}, urgency_index={urgency_index:.1f}, send_stall_risk_tier={send_stall_risk_tier}, memu_auth_ok={s.get('memu_auth_ok')}",
    ]
    OUT_MD.write_text('\n'.join(md) + '\n')
    print(f'wrote={OUT}')
    print(f'wrote={OUT_MD}')
    print(f'score={score} band={band}')


if __name__ == '__main__':
    main()
