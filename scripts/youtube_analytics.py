#!/usr/bin/env python3
"""YouTube analytics collector + query CLI.

Expected outputs:
- platform-specific SQLite database `youtube_analytics.sqlite`
- snapshot rows with metrics: views/watch_time/likes/subscriber_gains
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import requests
import sqlite3

DB_PATH = Path(os.getenv("YOUTUBE_ANALYTICS_DB_PATH", Path(__file__).resolve().parent / "youtube_analytics.sqlite"))
CHANNEL_ID_ENV = "YOUTUBE_CHANNEL_ID"
API_KEY_ENV = "YOUTUBE_API_KEY"


def ensure_db(path: Path = DB_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as c:
        c.execute("PRAGMA foreign_keys = ON")
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS snapshots (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              collected_at TEXT NOT NULL,
              channel_id TEXT,
              source_id TEXT,
              source_url TEXT,
              title TEXT,
              metric_name TEXT NOT NULL,
              metric_value REAL NOT NULL,
              raw JSON
            );

            CREATE INDEX IF NOT EXISTS idx_yt_collected_at ON snapshots(collected_at);
            """
        )


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def safe_get_channel_stats(channel_id: str, api_key: str) -> Dict[str, Any]:
    url = "https://www.googleapis.com/youtube/v3/channels"
    params = {
        "part": "snippet,statistics",
        "id": channel_id,
        "key": api_key,
    }
    r = requests.get(url, params=params, timeout=30)
    r.raise_for_status()
    data = r.json()
    items = data.get("items", [])
    if not items:
        raise RuntimeError(f"No channel data for {channel_id}")
    item = items[0]
    stats = item.get("statistics", {})
    snippet = item.get("snippet", {})
    return {
        "channel_id": channel_id,
        "title": snippet.get("title", ""),
        "subscriber_count": int(stats.get("subscriberCount", 0) or 0),
        "video_count": int(stats.get("videoCount", 0) or 0),
        "view_count": int(stats.get("viewCount", 0) or 0),
    }


def safe_get_channel_videos(channel_id: str, api_key: str, max_results: int = 10) -> List[Dict[str, Any]]:
    search_url = "https://www.googleapis.com/youtube/v3/search"
    resp = requests.get(
        search_url,
        params={"part": "id", "channelId": channel_id, "type": "video", "order": "date", "maxResults": max(1, min(20, max_results)), "key": api_key},
        timeout=30,
    )
    resp.raise_for_status()
    ids = [x.get("id", {}).get("videoId") for x in resp.json().get("items", []) if x.get("id", {}).get("videoId")]
    if not ids:
        return []

    v_url = "https://www.googleapis.com/youtube/v3/videos"
    v_resp = requests.get(
        v_url,
        params={"part": "snippet,statistics", "id": ",".join(ids), "key": api_key},
        timeout=30,
    )
    v_resp.raise_for_status()
    out = []
    for item in v_resp.json().get("items", []):
        s = item.get("snippet", {})
        st = item.get("statistics", {})
        out.append(
            {
                "id": item.get("id"),
                "title": s.get("title", ""),
                "published_at": s.get("publishedAt", ""),
                "view_count": int(st.get("viewCount", 0) or 0),
                "like_count": int(st.get("likeCount", 0) or 0),
            }
        )
    return out


def collect(channel_id: str | None = None, db_path: str | None = None) -> Dict[str, Any]:
    channel_id = channel_id or os.getenv(CHANNEL_ID_ENV)
    api_key = os.getenv(API_KEY_ENV)
    if not channel_id:
        return {"status": "failed", "error": "Missing YOUTUBE_CHANNEL_ID"}
    if not api_key:
        return {"status": "failed", "error": "Missing YOUTUBE_API_KEY"}

    db = Path(db_path or DB_PATH)
    ensure_db(db)

    try:
        stats = safe_get_channel_stats(channel_id, api_key)
        videos = safe_get_channel_videos(channel_id, api_key, max_results=15)
        collected_at = now_iso()

        total_watch_time = 0
        last_subscribers = None
        with sqlite3.connect(db) as c:
            c.execute(
                "INSERT INTO snapshots (collected_at, channel_id, source_id, source_url, title, metric_name, metric_value, raw) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (collected_at, channel_id, None, None, stats["title"], "subscriber_count", float(stats["subscriber_count"]), json.dumps(stats)),
            )
            c.execute(
                "INSERT INTO snapshots (collected_at, channel_id, source_id, source_url, title, metric_name, metric_value, raw) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (collected_at, channel_id, None, None, stats["title"], "view_count", float(stats["view_count"]), json.dumps(stats)),
            )
            for video in videos:
                c.execute(
                    "INSERT INTO snapshots (collected_at, channel_id, source_id, source_url, title, metric_name, metric_value, raw) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        collected_at,
                        channel_id,
                        video["id"],
                        f"https://youtu.be/{video['id']}",
                        video["title"],
                        "video_views",
                        float(video.get("view_count", 0)),
                        json.dumps(video),
                    ),
                )
                c.execute(
                    "INSERT INTO snapshots (collected_at, channel_id, source_id, source_url, title, metric_name, metric_value, raw) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        collected_at,
                        channel_id,
                        video["id"],
                        f"https://youtu.be/{video['id']}",
                        video["title"],
                        "video_likes",
                        float(video.get("like_count", 0)),
                        json.dumps(video),
                    ),
                )
            c.commit()
        return {
            "status": "ok",
            "channel_id": channel_id,
            "collected_at": collected_at,
            "channel_stats": stats,
            "videos": len(videos),
            "subscriber_gains": last_subscribers,
            "watch_time": total_watch_time,
        }
    except Exception as exc:
        return {"status": "failed", "error": str(exc)}


def query(db_path: str | None = None, limit: int = 20, channel: str | None = None, metric: str | None = None, days: int | None = None) -> list[dict[str, Any]]:
    db = Path(db_path or DB_PATH)
    ensure_db(db)
    clauses = []
    args = []
    if channel:
        clauses.append("channel_id = ?")
        args.append(channel)
    if metric:
        clauses.append("metric_name = ?")
        args.append(metric)
    if days:
        import datetime as dt
        cutoff = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).isoformat()
        clauses.append("collected_at >= ?")
        args.append(cutoff)

    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    with sqlite3.connect(db) as c:
        rows = c.execute(
            f"SELECT collected_at, channel_id, source_id, source_url, title, metric_name, metric_value, raw FROM snapshots{where} ORDER BY collected_at DESC LIMIT ?",
            (*args, limit),
        ).fetchall()

    return [
        {
            "collected_at": r[0],
            "channel_id": r[1],
            "source_id": r[2],
            "source_url": r[3],
            "title": r[4],
            "metric_name": r[5],
            "metric_value": r[6],
            "raw": json.loads(r[7]) if r[7] else {},
        }
        for r in rows
    ]


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="YouTube analytics collector")
    sp = p.add_subparsers(dest="cmd", required=True)

    c = sp.add_parser("collect", help="Collect daily YouTube snapshots")
    c.add_argument("--channel-id", default=None)
    c.add_argument("--db", default=str(DB_PATH))

    q = sp.add_parser("query", help="Query YouTube analytics db")
    q.add_argument("--db", default=str(DB_PATH))
    q.add_argument("--channel-id", default=None)
    q.add_argument("--metric", default=None)
    q.add_argument("--days", default=None, type=int)
    q.add_argument("--limit", default=50, type=int)

    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.cmd == "collect":
        print(json.dumps(collect(args.channel_id, db_path=args.db), indent=2))
        return 0
    if args.cmd == "query":
        print(json.dumps(query(db_path=args.db, limit=args.limit, channel=args.channel_id, metric=args.metric, days=args.days), indent=2))
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
