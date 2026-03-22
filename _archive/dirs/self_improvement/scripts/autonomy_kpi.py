#!/usr/bin/env python3
"""Compute agent autonomy KPI from trajectories DB."""
import sqlite3, json, sys, os

DB = os.path.join(os.path.dirname(__file__), "../tasks.db")

def main():
    c = sqlite3.connect(DB)
    rows = c.execute("""
        SELECT owner_agent,
               COUNT(*) total,
               SUM(CASE WHEN requires_human=0 THEN 1 ELSE 0 END) autonomous,
               AVG(CASE WHEN human_blocked_seconds IS NOT NULL THEN human_blocked_seconds ELSE 0 END) avg_blocked_s,
               AVG(success_score) avg_success
        FROM trajectories
        GROUP BY owner_agent
    """).fetchall()

    result = {}
    for ag, tot, aut, avg_b, avg_s in rows:
        result[ag or "unknown"] = {
            "total_tasks": tot,
            "autonomous_tasks": aut,
            "autonomy_pct": round(100 * aut / tot, 1) if tot else 0,
            "avg_blocked_s": round(avg_b or 0, 1),
            "avg_success_score": round(avg_s or 0, 3),
        }

    overall = c.execute("""
        SELECT COUNT(*), SUM(CASE WHEN requires_human=0 THEN 1 ELSE 0 END), AVG(success_score)
        FROM trajectories
    """).fetchone()
    tot, aut, avg_s = overall
    result["_team"] = {
        "total_tasks": tot,
        "autonomous_tasks": aut,
        "autonomy_pct": round(100 * aut / tot, 1) if tot else 0,
        "avg_success_score": round(avg_s or 0, 3),
    }
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
