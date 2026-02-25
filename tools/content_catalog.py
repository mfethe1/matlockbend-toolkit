#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import json
import sqlite3
from pathlib import Path

BASE = Path("artifacts/content_pipeline")
CAT_DB = BASE / "content_catalog.db"
IDEAS_DB = BASE / "ideas.db"
Y_DB = BASE / "youtube_metrics.db"
I_DB = BASE / "instagram_metrics.db"
X_DB = BASE / "x_metrics.db"


def conn() -> sqlite3.Connection:
    BASE.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(str(CAT_DB))
    c.executescript(
        """
        CREATE TABLE IF NOT EXISTS catalog (
          id INTEGER PRIMARY KEY,
          refreshed_at TEXT,
          window_days INTEGER,
          summary_json TEXT
        );
        """
    )
    return c


def _count_rows(db: Path, table: str, since_iso: str) -> int:
    if not db.exists():
        return 0
    c = sqlite3.connect(str(db))
    try:
        row = c.execute(f"SELECT COUNT(*) FROM {table} WHERE snapshot_at >= ?", (since_iso,)).fetchone()
        return int(row[0])
    except Exception:
        return 0


def _ideas_rollup(since_iso: str) -> dict:
    if not IDEAS_DB.exists():
        return {}
    c = sqlite3.connect(str(IDEAS_DB))
    out = {}
    for status in ["proposed", "accepted", "rejected", "produced", "duplicate"]:
        row = c.execute(
            "SELECT COUNT(*) FROM ideas WHERE status=? AND created_at >= ?",
            (status, since_iso),
        ).fetchone()
        out[status] = int(row[0])
    return out


def refresh(days: int) -> dict:
    since = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)
    since_iso = since.isoformat()

    summary = {
        "since": since_iso,
        "ideas": _ideas_rollup(since_iso),
        "youtube_snapshots": _count_rows(Y_DB, "channel_daily", since_iso),
        "instagram_snapshots": _count_rows(I_DB, "account_daily", since_iso),
        "x_snapshots": _count_rows(X_DB, "account_daily", since_iso),
    }

    c = conn()
    c.execute(
        "INSERT INTO catalog(refreshed_at, window_days, summary_json) VALUES(?,?,?)",
        (dt.datetime.now(dt.timezone.utc).isoformat(), days, json.dumps(summary)),
    )
    c.commit()
    return summary


def latest() -> dict:
    c = conn()
    row = c.execute("SELECT refreshed_at, window_days, summary_json FROM catalog ORDER BY id DESC LIMIT 1").fetchone()
    if not row:
        return {}
    return {"refreshed_at": row[0], "window_days": row[1], "summary": json.loads(row[2])}


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("refresh")
    r.add_argument("--days", type=int, default=90)
    sub.add_parser("latest")
    a = ap.parse_args()
    if a.cmd == "refresh":
        print(json.dumps(refresh(a.days), indent=2))
    else:
        print(json.dumps(latest(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
