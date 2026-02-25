#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import json
import sqlite3
from pathlib import Path

BASE = Path("artifacts/inbound_sales")
DB = BASE / "pipeline.db"
NOTIFY_LOG = BASE / "notifications.jsonl"
ACTIVE_STAGES = {"qualified", "meeting", "proposal", "negotiation", "nurture"}


def parse_ts(value: str | None) -> dt.datetime | None:
    if not value:
        return None
    try:
        return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except Exception:
        return None


def main() -> int:
    ap = argparse.ArgumentParser(description="Outreach pipeline health + follow-up SLA")
    ap.add_argument("--db", default=str(DB))
    ap.add_argument("--stale-hours", type=int, default=72)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    db = Path(args.db)
    if not db.exists():
        print(json.dumps({"ok": False, "error": f"missing db: {db}"}, indent=2))
        return 1

    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    totals = c.execute("SELECT COUNT(*) AS n FROM emails").fetchone()["n"]
    by_bucket = {
        r["action_bucket"] or "none": r["n"]
        for r in c.execute("SELECT action_bucket, COUNT(*) AS n FROM emails GROUP BY action_bucket")
    }
    by_stage = {
        r["stage_state"] or "new": r["n"]
        for r in c.execute("SELECT stage_state, COUNT(*) AS n FROM emails GROUP BY stage_state")
    }

    rows = c.execute(
        """
        SELECT e.id, e.sender, e.subject, e.stage_state, e.received_at,
               MAX(sa.at) AS last_stage_at
        FROM emails e
        LEFT JOIN stage_audit sa ON sa.email_id = e.id
        WHERE e.archived=0 AND e.non_lead_label IS NULL
        GROUP BY e.id
        """
    ).fetchall()

    now = dt.datetime.now(dt.timezone.utc)
    stale = []
    for r in rows:
        stage = (r["stage_state"] or "new").lower()
        if stage not in ACTIVE_STAGES:
            continue
        pivot = parse_ts(r["last_stage_at"]) or parse_ts(r["received_at"])
        if not pivot:
            continue
        age_h = (now - pivot.astimezone(dt.timezone.utc)).total_seconds() / 3600.0
        if age_h >= args.stale_hours:
            stale.append(
                {
                    "id": r["id"],
                    "stage": stage,
                    "age_hours": round(age_h, 1),
                    "sender": r["sender"],
                    "subject": r["subject"],
                }
            )

    notify_lines = 0
    if NOTIFY_LOG.exists():
        notify_lines = sum(1 for _ in NOTIFY_LOG.open("r", encoding="utf-8", errors="ignore"))

    out = {
        "ok": True,
        "db": str(db),
        "totals": totals,
        "bucket_counts": by_bucket,
        "stage_counts": by_stage,
        "followup_sla_hours": args.stale_hours,
        "stale_followups": stale,
        "stale_count": len(stale),
        "escalation_events": notify_lines,
        "healthy": len(stale) == 0,
    }

    if args.json:
        print(json.dumps(out, indent=2))
    else:
        print(f"healthy={out['healthy']} total={totals} stale={len(stale)} escalations={notify_lines}")
        if stale:
            for s in stale[:10]:
                print(f"- #{s['id']} {s['stage']} age={s['age_hours']}h {s['sender']} :: {s['subject']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
