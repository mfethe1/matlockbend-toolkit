#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import json
import sqlite3
from pathlib import Path

DB = Path("artifacts/content_pipeline/x_metrics.db")


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def conn() -> sqlite3.Connection:
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(str(DB))
    c.executescript(
        """
        CREATE TABLE IF NOT EXISTS account_daily (
          id INTEGER PRIMARY KEY,
          snapshot_at TEXT,
          followers INTEGER,
          follower_gain INTEGER,
          profile_clicks INTEGER
        );
        CREATE TABLE IF NOT EXISTS post_daily (
          id INTEGER PRIMARY KEY,
          snapshot_at TEXT,
          post_id TEXT,
          text TEXT,
          impressions INTEGER,
          likes INTEGER,
          replies INTEGER,
          reposts INTEGER,
          bookmarks INTEGER,
          engagement_rate REAL
        );
        """
    )
    return c


def collect(path: str) -> dict:
    data = json.loads(Path(path).read_text())
    c = conn()
    ts = data.get("snapshot_at") or now_iso()
    acct = data.get("account", {})
    c.execute(
        "INSERT INTO account_daily(snapshot_at, followers, follower_gain, profile_clicks) VALUES(?,?,?,?)",
        (ts, acct.get("followers", 0), acct.get("follower_gain", 0), acct.get("profile_clicks", 0)),
    )
    count = 0
    for p in data.get("posts", []):
        c.execute(
            "INSERT INTO post_daily(snapshot_at, post_id, text, impressions, likes, replies, reposts, bookmarks, engagement_rate) VALUES(?,?,?,?,?,?,?,?,?)",
            (ts, p.get("post_id", ""), p.get("text", ""), p.get("impressions", 0), p.get("likes", 0), p.get("replies", 0), p.get("reposts", 0), p.get("bookmarks", 0), p.get("engagement_rate", 0.0)),
        )
        count += 1
    c.commit()
    return {"ok": True, "snapshot_at": ts, "posts": count}


def query(limit: int) -> list[dict]:
    c = conn()
    rows = c.execute(
        "SELECT snapshot_at, followers, follower_gain, profile_clicks FROM account_daily ORDER BY snapshot_at DESC LIMIT ?",
        (limit,),
    ).fetchall()
    return [{"snapshot_at": r[0], "followers": r[1], "follower_gain": r[2], "profile_clicks": r[3]} for r in rows]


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
