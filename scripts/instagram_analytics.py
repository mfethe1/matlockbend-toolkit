#!/usr/bin/env python3
"""Instagram analytics collector + query CLI.

Uses Instagram Graph API metrics where available.

Output DB: instagram_analytics.sqlite
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Dict, List

import requests
import sqlite3

DB_PATH = Path(__file__).resolve().parent / "instagram_analytics.sqlite"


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
              account_id TEXT,
              source_id TEXT,
              source_url TEXT,
              title TEXT,
              metric_name TEXT NOT NULL,
              metric_value REAL NOT NULL,
              raw JSON
            );

            CREATE INDEX IF NOT EXISTS idx_ig_collected_at ON snapshots(collected_at);
            """
        )


def _graph_headers(token: str) -> Dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _request_graph(url: str, token: str, params: Dict[str, Any] | None = None) -> Dict[str, Any]:
    r = requests.get(url, headers=_graph_headers(token), params=params, timeout=30)
    if r.status_code == 429:
        raise RuntimeError("instagram_rate_limited")
    if r.status_code == 401:
        raise RuntimeError("instagram_auth_failed")
    if r.status_code >= 400:
        raise RuntimeError(f"instagram_api_{r.status_code}_{r.text[:180]}")
    return r.json()


def _collect_account_metrics(account_id: str, token: str) -> Dict[str, Any]:
    # account-level follower and media metrics
    data = _request_graph(
        f"https://graph.facebook.com/v22.0/{account_id}",
        token=token,
        params={"fields": "username,name,followers_count,media_count"},
    )
    return {
        "account_id": account_id,
        "username": data.get("username", ""),
        "name": data.get("name", ""),
        "followers_count": int(data.get("followers_count", 0) or 0),
        "media_count": int(data.get("media_count", 0) or 0),
    }


def _collect_recent_media(account_id: str, token: str, limit: int = 12) -> List[Dict[str, Any]]:
    # Read most recent media nodes; then fetch each media's insights in best effort.
    media_root = _request_graph(
        f"https://graph.facebook.com/v22.0/{account_id}/media",
        token=token,
        params={"fields": "id,caption,media_url,permalink,timestamp", "limit": max(1, min(25, limit))},
    )

    out: List[Dict[str, Any]] = []
    for row in media_root.get("data", []):
        media_id = row.get("id")
        if not media_id:
            continue

        # Some accounts expose insights without all metrics; keep best-effort.
        row_metrics: Dict[str, Any] = {}
        try:
            metrics = _request_graph(
                f"https://graph.facebook.com/v22.0/{media_id}/insights",
                token=token,
                params={"metric": "impressions,engagement,likes,saved,reach"},
            )
            for m in metrics.get("data", []) or []:
                vals = m.get("values") or []
                if not vals:
                    continue
                row_metrics[m.get("name")] = vals[-1].get("value", 0)
        except Exception:
            row_metrics = {}

        out.append(
            {
                "id": media_id,
                "permalink": row.get("permalink"),
                "caption": row.get("caption", ""),
                "timestamp": row.get("timestamp", ""),
                "impressions": float(row_metrics.get("impressions", 0) or 0),
                "engagement": float(row_metrics.get("engagement", 0) or 0),
                "likes": float(row_metrics.get("likes", 0) or 0),
            }
        )
    return out


def collect(
    account_id: str | None = None,
    token: str | None = None,
    db_path: str | None = None,
    media_limit: int = 12,
) -> Dict[str, Any]:
    account_id = account_id or __import__("os").environ.get("INSTAGRAM_ACCOUNT_ID")
    token = token or __import__("os").environ.get("INSTAGRAM_ACCESS_TOKEN")
    if not account_id:
        return {"status": "failed", "error": "Missing account id: pass --account-id or INSTAGRAM_ACCOUNT_ID"}
    if not token:
        return {"status": "failed", "error": "Missing token: pass --token or INSTAGRAM_ACCESS_TOKEN"}

    db = Path(db_path or DB_PATH)
    ensure_db(db)

    try:
        account = _collect_account_metrics(account_id, token)
        media = _collect_recent_media(account_id, token, limit=media_limit)
        at = now_iso()

        with sqlite3.connect(db) as c:
            c.execute(
                "INSERT INTO snapshots (collected_at, account_id, source_id, source_url, title, metric_name, metric_value, raw) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (at, account_id, account_id, f"https://instagram.com/{account['username']}", "followers", "followers", float(account["followers_count"]), json.dumps(account)),
            )

            for row in media:
                url = row["permalink"]
                title = (row["caption"] or "")[:120]
                base = {
                    "media_id": row["id"],
                    "permalink": url,
                }
                c.execute(
                    "INSERT INTO snapshots (collected_at, account_id, source_id, source_url, title, metric_name, metric_value, raw) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (at, account_id, row["id"], url, title, "impressions", float(row["impressions"]), json.dumps(base | {"metric": "impressions", "value": row["impressions"]})),
                )
                c.execute(
                    "INSERT INTO snapshots (collected_at, account_id, source_id, source_url, title, metric_name, metric_value, raw) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (at, account_id, row["id"], url, title, "engagement", float(row["engagement"]), json.dumps(base | {"metric": "engagement", "value": row["engagement"]})),
                )
                c.execute(
                    "INSERT INTO snapshots (collected_at, account_id, source_id, source_url, title, metric_name, metric_value, raw) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (at, account_id, row["id"], url, title, "likes", float(row["likes"]), json.dumps(base | {"metric": "likes", "value": row["likes"]})),
                )
            c.commit()

        return {"status": "ok", "account_id": account_id, "collected_at": at, "followers": account["followers_count"], "posts": len(media)}
    except Exception as exc:
        return {"status": "failed", "error": str(exc)}


def query(db_path: str | None = None, limit: int = 20, account_id: str | None = None, metric: str | None = None, days: int | None = None) -> list[dict[str, Any]]:
    db = Path(db_path or DB_PATH)
    ensure_db(db)

    clauses: List[str] = []
    args: List[Any] = []
    if account_id:
        clauses.append("account_id = ?")
        args.append(account_id)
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
            f"SELECT collected_at, account_id, source_id, source_url, title, metric_name, metric_value, raw FROM snapshots{where} ORDER BY collected_at DESC LIMIT ?",
            (*args, limit),
        ).fetchall()

    return [
        {
            "collected_at": r[0],
            "account_id": r[1],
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
    p = argparse.ArgumentParser(description="Instagram analytics collector")
    sp = p.add_subparsers(dest="cmd", required=True)

    c = sp.add_parser("collect", help="Collect Instagram snapshots")
    c.add_argument("--account-id", default=None)
    c.add_argument("--token", default=None)
    c.add_argument("--db", default=str(DB_PATH))
    c.add_argument("--media-limit", default=12, type=int)

    q = sp.add_parser("query", help="Query Instagram analytics")
    q.add_argument("--db", default=str(DB_PATH))
    q.add_argument("--account-id", default=None)
    q.add_argument("--metric", default=None)
    q.add_argument("--days", default=None, type=int)
    q.add_argument("--limit", default=50, type=int)

    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.cmd == "collect":
        print(json.dumps(collect(args.account_id, args.token, args.db, media_limit=args.media_limit), indent=2))
        return 0
    if args.cmd == "query":
        print(json.dumps(query(db_path=args.db, limit=args.limit, account_id=args.account_id, metric=args.metric, days=args.days), indent=2))
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
