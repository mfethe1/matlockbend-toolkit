#!/usr/bin/env python3
"""X (Twitter) analytics collector + query CLI.

Stores:
- per-post metrics snapshots
- account-level followers over time

Output DB: x_analytics.sqlite
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Dict, List

import requests
import sqlite3

DB_PATH = Path(__file__).resolve().parent / "x_analytics.sqlite"


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def ensure_db(path: Path = DB_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as c:
        c.execute("PRAGMA foreign_keys = ON")
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS snapshots (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              collected_at TEXT NOT NULL,
              account_handle TEXT,
              source_id TEXT,
              source_url TEXT,
              title TEXT,
              metric_name TEXT NOT NULL,
              metric_value REAL NOT NULL,
              raw JSON
            );

            CREATE INDEX IF NOT EXISTS idx_x_collected_at ON snapshots(collected_at);
            """
        )


def _auth_headers() -> Dict[str, str]:
    token = (
        # Prefer provided token for v2 API calls
        __import__("os").environ.get("X_BEARER_TOKEN")
        or __import__("os").environ.get("TWITTER_BEARER_TOKEN")
    )
    if not token:
        return {}
    return {"Authorization": f"Bearer {token}"}


def _safe_get(url: str, params: Dict[str, Any] | None = None) -> requests.Response:
    headers = _auth_headers()
    if not headers:
        raise RuntimeError("Missing X/Twitter bearer token: X_BEARER_TOKEN or TWITTER_BEARER_TOKEN")

    resp = requests.get(url, headers=headers, params=params, timeout=30)
    if resp.status_code == 429:
        raise RuntimeError("twitter_rate_limited")
    if resp.status_code >= 400:
        raise RuntimeError(f"twitter_api_{resp.status_code}_{resp.text[:200]}")
    return resp


def _resolve_user_id(handle: str, headers: Dict[str, str]) -> str:
    r = requests.get(
        "https://api.twitter.com/2/users/by/username/" + handle.lstrip("@"),
        headers=headers,
        timeout=30,
    )
    if r.status_code >= 400:
        raise RuntimeError(f"twitter_user_lookup_failed_{r.status_code}")
    data = r.json().get("data") or {}
    if not data.get("id"):
        raise RuntimeError("twitter_user_not_found")
    return str(data["id"])


def _get_user_metrics(user_id: str) -> Dict[str, Any]:
    headers = _auth_headers()
    if not headers:
        raise RuntimeError("Missing X/Twitter bearer token")

    r = _safe_get(f"https://api.twitter.com/2/users/{user_id}", params={"user.fields": "public_metrics"})
    user = r.json().get("data", {})
    metrics = user.get("public_metrics", {})
    return {
        "followers_count": int(metrics.get("followers_count", 0) or 0),
        "following_count": int(metrics.get("following_count", 0) or 0),
        "tweet_count": int(metrics.get("tweet_count", 0) or 0),
        "listed_count": int(metrics.get("listed_count", 0) or 0),
        "name": user.get("name"),
        "username": user.get("username"),
    }


def _get_recent_tweets(user_id: str, max_results: int = 30) -> List[Dict[str, Any]]:
    headers = _auth_headers()
    if not headers:
        raise RuntimeError("Missing X/Twitter bearer token")
    params = {
        "max_results": max(5, min(100, max_results)),
        "tweet.fields": "created_at,public_metrics,public_metrics,conversation_id",
        "exclude": "replies,retweets",
    }
    r = _safe_get(f"https://api.twitter.com/2/users/{user_id}/tweets", params=params)
    data = r.json().get("data", []) or []
    rows: List[Dict[str, Any]] = []
    for t in data:
        m = t.get("public_metrics", {})
        rows.append(
            {
                "id": t.get("id"),
                "text": t.get("text", ""),
                "created_at": t.get("created_at", ""),
                "impressions": int(m.get("impression_count", 0) or 0),
                "likes": int(m.get("like_count", 0) or 0),
                "retweets": int(m.get("retweet_count", 0) or 0),
                "replies": int(m.get("reply_count", 0) or 0),
                "quotes": int(m.get("quote_count", 0) or 0),
            }
        )
    return rows


def collect(handle: str | None = None, max_tweets: int = 30, db_path: str | None = None) -> Dict[str, Any]:
    if not handle:
        handle = __import__("os").environ.get("X_HANDLE")
    if not handle:
        return {"status": "failed", "error": "Missing handle: pass --handle or X_HANDLE"}

    db = Path(db_path or DB_PATH)
    ensure_db(db)

    headers = _auth_headers()
    if not headers:
        return {"status": "failed", "error": "Missing X/Twitter bearer token"}

    try:
        user_id = _resolve_user_id(handle, headers)
        user_metrics = _get_user_metrics(user_id)
        tweets = _get_recent_tweets(user_id, max_results=max_tweets)

        now = now_iso()
        with sqlite3.connect(db) as c:
            # Account-level growth metric snapshots
            c.execute(
                "INSERT INTO snapshots (collected_at, account_handle, source_id, source_url, title, metric_name, metric_value, raw) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (now, handle, user_id, f"https://x.com/{handle.lstrip('@')}", "followers", "followers", float(user_metrics["followers_count"]), json.dumps(user_metrics)),
            )

            # Per-post metrics
            for t in tweets:
                url = f"https://x.com/{handle.lstrip('@')}/status/{t['id']}"
                base = {"handle": handle, "tweet_id": t["id"], "created_at": t.get("created_at", ""), "text": t["text"]}

                c.execute(
                    "INSERT INTO snapshots (collected_at, account_handle, source_id, source_url, title, metric_name, metric_value, raw) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (now, handle, t["id"], url, (t["text"] or "")[:120], "impressions", float(t["impressions"]), json.dumps(base | {"metric": "impressions", "value": t["impressions"]})),
                )
                c.execute(
                    "INSERT INTO snapshots (collected_at, account_handle, source_id, source_url, title, metric_name, metric_value, raw) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (now, handle, t["id"], url, (t["text"] or "")[:120], "likes", float(t["likes"]), json.dumps(base | {"metric": "likes", "value": t["likes"]})),
                )
                engagement = t["likes"] + t["retweets"] + t["replies"] + t["quotes"]
                c.execute(
                    "INSERT INTO snapshots (collected_at, account_handle, source_id, source_url, title, metric_name, metric_value, raw) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (now, handle, t["id"], url, (t["text"] or "")[:120], "engagement", float(engagement), json.dumps(base | {"metric": "engagement", "value": engagement})),
                )
            c.commit()
        return {
            "status": "ok",
            "handle": handle,
            "collected_at": now,
            "account_followers": user_metrics.get("followers_count", 0),
            "posts": len(tweets),
        }
    except Exception as exc:
        return {"status": "failed", "error": str(exc)}


def query(db_path: str | None = None, limit: int = 20, handle: str | None = None, metric: str | None = None, days: int | None = None) -> list[dict[str, Any]]:
    db = Path(db_path or DB_PATH)
    ensure_db(db)

    clauses: List[str] = []
    args: List[Any] = []
    if handle:
        clauses.append("account_handle = ?")
        args.append(handle)
    if metric:
        clauses.append("metric_name = ?")
        args.append(metric)
    if days:
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        clauses.append("collected_at >= ?")
        args.append(cutoff)

    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    with sqlite3.connect(db) as c:
        rows = c.execute(
            f"SELECT collected_at, account_handle, source_id, source_url, title, metric_name, metric_value, raw FROM snapshots{where} ORDER BY collected_at DESC LIMIT ?",
            (*args, limit),
        ).fetchall()

    return [
        {
            "collected_at": r[0],
            "account": r[1],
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
    p = argparse.ArgumentParser(description="X analytics collector")
    sp = p.add_subparsers(dest="cmd", required=True)

    c = sp.add_parser("collect", help="Collect X snapshots")
    c.add_argument("--handle", default=None)
    c.add_argument("--max-tweets", default=30, type=int)
    c.add_argument("--db", default=str(DB_PATH))

    q = sp.add_parser("query", help="Query X analytics")
    q.add_argument("--db", default=str(DB_PATH))
    q.add_argument("--handle", default=None)
    q.add_argument("--metric", default=None)
    q.add_argument("--days", default=None, type=int)
    q.add_argument("--limit", default=50, type=int)

    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.cmd == "collect":
        print(json.dumps(collect(args.handle, max_tweets=args.max_tweets, db_path=args.db), indent=2))
        return 0
    if args.cmd == "query":
        print(json.dumps(query(db_path=args.db, limit=args.limit, handle=args.handle, metric=args.metric, days=args.days), indent=2))
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
