#!/usr/bin/env python3
"""Normalize trajectory model_used IDs to canonical provider/model strings and backfill."""
import sqlite3, json, sys
from pathlib import Path

DB = Path(__file__).parent.parent / "tasks.db"

CANONICAL = {
    "gpt-5.3-codex":          "openai-codex/gpt-5.3-codex",
    "gpt-5.3-codex-spark":    "openai-codex/gpt-5.3-codex-spark",
    "gemini-1.5-flash":       "google/gemini-1.5-flash",
    "gemini-1.5-pro":         "google/gemini-1.5-pro",
    "gemini-3-pro":           "google/gemini-3-pro",
    "gemini-3.1-pro-preview": "google/gemini-3.1-pro-preview",
    "claude-opus-4-6":        "anthropic/claude-opus-4-6",
    "claude-sonnet-4-6":      "anthropic/claude-sonnet-4-6",
    "qwen2.5:3b":             "ollama/qwen2.5:3b",
    "qwen2.5:7b":             "ollama/qwen2.5:7b",
}

def run(dry_run=False):
    db = sqlite3.connect(DB)
    changed = 0
    for raw, canonical in CANONICAL.items():
        rows = db.execute(
            "SELECT COUNT(*) FROM trajectories WHERE model_used=?", (raw,)
        ).fetchone()[0]
        if rows:
            if not dry_run:
                db.execute(
                    "UPDATE trajectories SET model_used=? WHERE model_used=?",
                    (canonical, raw)
                )
            changed += rows
            print(f"  {'[DRY] ' if dry_run else ''}'{raw}' -> '{canonical}' ({rows} rows)")
    if not dry_run:
        db.commit()
    db.close()
    return changed

if __name__ == "__main__":
    dry = "--dry" in sys.argv
    print(f"Normalizing trajectory model_used IDs {'(dry run)' if dry else ''}...")
    n = run(dry_run=dry)
    print(f"Done. {n} rows {'would be ' if dry else ''}updated.")
