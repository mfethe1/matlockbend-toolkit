#!/usr/bin/env python3
"""Generate daily content performance briefing from the rolling catalog."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

from content_pipeline import query_catalog, DEFAULT_CATALOG_DB


def summarize_last_days(days: int = 7, platform: str | None = None, top_n: int = 10) -> Dict[str, Any]:
    rows = query_catalog(catalog_db=DEFAULT_CATALOG_DB, days=days, platform=platform, limit=5000)

    metrics = defaultdict(float)
    top_content = defaultdict(float)
    platform_counts: Dict[str, int] = defaultdict(int)

    for r in rows:
        k = f"{r['platform']}:{r['metric_name']}"
        metrics[k] += float(r.get("metric_value") or 0.0)
        platform_counts[r["platform"]] += 1

        # score content by impressions/engagement for top list
        if r["metric_name"] in {"impressions", "video_views", "video_likes", "likes", "engagement", "watch_time", "subscriber_count"}:
            title = (r.get("title") or "")[:120]
            if title:
                key = f"{r['platform']}::{title}"
                top_content[key] += float(r.get("metric_value") or 0.0)

    best = sorted(top_content.items(), key=lambda kv: kv[1], reverse=True)[:top_n]
    return {
        "window_days": days,
        "window_from": (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(),
        "window_to": datetime.now(timezone.utc).isoformat(),
        "totals_by_metric": dict(metrics),
        "counts_by_platform": dict(platform_counts),
        "top_content": [{"content": k.split("::", 1)[1], "score": v} for k, v in best],
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Daily content briefing")
    parser.add_argument("--days", default=7, type=int)
    parser.add_argument("--platform", default=None)
    parser.add_argument("--top", default=10, type=int)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    report = summarize_last_days(days=args.days, platform=args.platform, top_n=args.top)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"[Daily briefing] days={args.days}, platform={args.platform or 'all'}")
        print(f"Generated: {report['generated_at']}")
        print("Totals:")
        for k, v in report["totals_by_metric"].items():
            print(f" - {k}: {v:,.0f}")
        print("Counts:")
        for k, v in report["counts_by_platform"].items():
            print(f" - {k}: {v}")
        print("Top content:")
        for item in report["top_content"]:
            print(f" - {item['score']:,.0f}: {item['content']}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
