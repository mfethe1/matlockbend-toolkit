#!/usr/bin/env python3
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import json
import math
import re

LOG_GLOB = "outreach/send_log_*.txt"
OUT = Path("outreach/conversion_metrics.json")
FOLLOWUP_DAYS = 3


def parse_row(line: str) -> dict | None:
    ts = re.match(r"^(\S+)", line)
    recipient = re.search(r"recipient=([^/ ]+)", line)
    company = re.search(r"company=([^/]+)", line)
    status = re.search(r"status=([^/]+)", line)
    msg_type = re.search(r"type=([^/ ]+)", line)
    if not (ts and recipient and status):
        return None
    sent_at = datetime.fromisoformat(ts.group(1).replace("Z", "+00:00"))
    return {
        "sent_at": sent_at,
        "recipient": recipient.group(1).strip(),
        "company": (company.group(1).strip() if company else "unknown"),
        "status": status.group(1).strip().upper(),
        "type": (msg_type.group(1).strip() if msg_type else "initial"),
    }


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    if len(values) == 1:
        return float(values[0])
    rank = (len(values) - 1) * p
    low = math.floor(rank)
    high = math.ceil(rank)
    if low == high:
        return float(values[low])
    return float(values[low] + (values[high] - values[low]) * (rank - low))


def main() -> None:
    import glob as _glob
    log_files = sorted(_glob.glob(LOG_GLOB))
    if not log_files:
        print("missing_log")
        return

    all_lines = []
    for lf in log_files:
        all_lines.extend(Path(lf).read_text().splitlines())
    rows = [r for r in (parse_row(l) for l in all_lines) if r]
    now = datetime.now(timezone.utc)
    status = Counter(r["status"] for r in rows)

    delivered = status.get("SENT", 0)
    replied = status.get("REPLIED", 0) + status.get("REPLY", 0)
    bounced = status.get("BOUNCED", 0) + status.get("FAILED", 0)

    # Merge reply_count from check_replies.py patch if available and higher
    if OUT.exists():
        try:
            existing = json.loads(OUT.read_text())
            patched_reply_count = existing.get("reply_count", 0)
            if patched_reply_count > replied:
                replied = patched_reply_count
        except Exception:
            pass

    # Build per-recipient latest follow-up timestamp (for dedup: skip if already followed up)
    latest_followup: dict[str, float] = {}
    for r in rows:
        if r["status"] == "SENT" and r.get("type") == "followup":
            ts = r["sent_at"].timestamp()
            if ts > latest_followup.get(r["recipient"], 0):
                latest_followup[r["recipient"]] = ts

    overdue = []
    seen_overdue: set[str] = set()
    for r in rows:
        # Only consider initial sends (no type field) as candidates for follow-up
        if r.get("type") == "followup":
            continue
        due = r["sent_at"].timestamp() + FOLLOWUP_DAYS * 86400
        if now.timestamp() >= due and r["status"] == "SENT":
            # Skip if a follow-up was already sent after the due date
            if latest_followup.get(r["recipient"], 0) > due:
                continue
            # Dedup: only one entry per recipient in the overdue queue
            if r["recipient"] in seen_overdue:
                continue
            seen_overdue.add(r["recipient"])
            age_days = int((now.timestamp() - due) // 86400)
            priority = "P1" if age_days >= 2 else "P2"
            overdue_seconds = max(0, now.timestamp() - due)
            overdue_hours = round(overdue_seconds / 3600, 2)
            urgency_score = round(min(100.0, 40.0 + overdue_hours / 2.0 + (20.0 if priority == "P1" else 0.0)), 2)
            overdue.append({
                "recipient": r["recipient"],
                "company": r["company"],
                "due_at": datetime.fromtimestamp(due, tz=timezone.utc).isoformat(),
                "age_days_overdue": age_days,
                "overdue_hours": overdue_hours,
                "priority": priority,
                "urgency_score": urgency_score,
            })

    send_recency_hours = ((now - max(r["sent_at"] for r in rows)).total_seconds() / 3600) if rows else None
    followup_pressure_index = round(min(100.0, ((len(overdue) / len(rows)) * 100.0) if rows else 0.0), 2)
    recency_penalty = min(25.0, (send_recency_hours / 24.0) * 5.0) if send_recency_hours is not None else 25.0
    funnel_health_score = round(max(0.0, min(100.0, (40.0 * ((replied / delivered) if delivered else 0.0)) + (40.0 * ((delivered / len(rows)) if rows else 0.0)) + (20.0 * (1.0 - ((bounced / len(rows)) if rows else 0.0)) - recency_penalty))), 2)

    overdue_hours_values = sorted(r["overdue_hours"] for r in overdue)
    overdue_hours_p50 = round(percentile(overdue_hours_values, 0.50), 2)
    overdue_hours_p90 = round(percentile(overdue_hours_values, 0.90), 2)
    overdue_hours_max = round(max(overdue_hours_values), 2) if overdue_hours_values else 0.0
    followup_sla_breach_rate = round((len(overdue) / delivered) if delivered else 0.0, 4)
    required_followups_per_day_7d_clear = round((len(overdue) / 7.0), 2)

    payload = {
        "generated_at": now.isoformat(),
        "total": len(rows),
        "status_counts": dict(status),
        "delivery_rate": round((delivered / len(rows)) if rows else 0.0, 4),
        "reply_rate": round((replied / delivered) if delivered else 0.0, 4),
        "bounce_rate": round((bounced / len(rows)) if rows else 0.0, 4),
        "send_recency_hours": round(send_recency_hours, 2) if send_recency_hours is not None else None,
        "followup_pressure_index": followup_pressure_index,
        "funnel_health_score": funnel_health_score,
        "followups_due": len(overdue),
        "followups_p1": sum(1 for r in overdue if r["priority"] == "P1"),
        "followup_sla_breach_rate": followup_sla_breach_rate,
        "required_followups_per_day_7d_clear": required_followups_per_day_7d_clear,
        "followup_overdue_hours_p50": overdue_hours_p50,
        "followup_overdue_hours_p90": overdue_hours_p90,
        "followup_overdue_hours_max": overdue_hours_max,
        "followup_queue": sorted(overdue, key=lambda r: (r["priority"], -r.get("urgency_score", 0), -r["age_days_overdue"])),
    }

    OUT.write_text(json.dumps(payload, indent=2))
    print(f"wrote={OUT}")
    print(
        f"delivery_rate={payload['delivery_rate']:.2%} reply_rate={payload['reply_rate']:.2%} "
        f"bounce_rate={payload['bounce_rate']:.2%} followups_due={payload['followups_due']} p1={payload['followups_p1']} "
        f"pressure={payload['followup_pressure_index']:.2f} health_score={payload['funnel_health_score']:.2f}"
    )


if __name__ == "__main__":
    main()
