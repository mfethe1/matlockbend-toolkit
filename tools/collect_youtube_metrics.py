#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import json
import sqlite3
from pathlib import Path

DB = Path("artifacts/content_pipeline/youtube_metrics.db")


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def conn() -> sqlite3.Connection:
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(str(DB))
    c.executescript(
        """
        CREATE TABLE IF NOT EXISTS channel_daily (
          id INTEGER PRIMARY KEY,
          snapshot_at TEXT,
          views INTEGER,
          watch_time_minutes REAL,
          likes INTEGER,
          subscriber_gain INTEGER
        );
        CREATE TABLE IF NOT EXISTS video_daily (
          id INTEGER PRIMARY KEY,
          snapshot_at TEXT,
          video_id TEXT,
          title TEXT,
          views INTEGER,
          likes INTEGER,
          watch_time_minutes REAL
        );
        """
    )
    return c


def collect(path: str) -> dict:
    data = json.loads(Path(path).read_text())
    c = conn()
    ts = data.get("snapshot_at") or now_iso()
    ch = data.get("channel", {})
    c.execute(
        "INSERT INTO channel_daily(snapshot_at, views, watch_time_minutes, likes, subscriber_gain) VALUES(?,?,?,?,?)",
        (ts, ch.get("views", 0), ch.get("watch_time_minutes", 0.0), ch.get("likes", 0), ch.get("subscriber_gain", 0)),
    )
    count = 0
    for v in data.get("videos", []):
        c.execute(
            "INSERT INTO video_daily(snapshot_at, video_id, title, views, likes, watch_time_minutes) VALUES(?,?,?,?,?,?)",
            (ts, v.get("video_id", ""), v.get("title", ""), v.get("views", 0), v.get("likes", 0), v.get("watch_time_minutes", 0.0)),
        )
        count += 1
    c.commit()
    return {"ok": True, "snapshot_at": ts, "videos": count}


def query(limit: int) -> list[dict]:
    c = conn()
    rows = c.execute(
        "SELECT snapshot_at, views, watch_time_minutes, likes, subscriber_gain FROM channel_daily ORDER BY snapshot_at DESC LIMIT ?",
        (limit,),
    ).fetchall()
    return [{"snapshot_at": r[0], "views": r[1], "watch_time_minutes": r[2], "likes": r[3], "subscriber_gain": r[4]} for r in rows]


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collect")
    c.add_argument("--input-json", required=True)
    q = sub.add_parser("query")
    q.add_argument("--limit", type=int, default=30)
    a = ap.parse_args()
    if a.cmd == "collect":
        print(json.dumps(collect(a.input_json), indent=2))
    else:
        print(json.dumps(query(a.limit), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
