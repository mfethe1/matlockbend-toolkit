#!/usr/bin/env python3
"""Append a structured checkpoint entry to agent-coordination/BACKLOG.md.

Usage:
  ./agent_checkpoint.py --agent Macklemore --did "sent 10 emails" --next "monitor replies" --need "none"

This is intentionally simple (no deps) and safe (append-only).
"""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKLOG = ROOT / "BACKLOG.md"


def sanitize(text: str) -> str:
    """Sanitize text to be safe for markdown list items."""
    if not text:
        return "none"
    # Replace newlines with spaces
    text = text.replace("\n", " ").replace("\r", "")
    # Replace backticks with single quotes to prevent markdown code block issues
    text = text.replace("`", "'")
    return text.strip()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", required=True)
    ap.add_argument("--did", required=True)
    ap.add_argument("--next", required=True)
    ap.add_argument("--need", default="none")
    args = ap.parse_args()

    # Sanitize inputs
    did = sanitize(args.did)
    next_step = sanitize(args.next)
    need = sanitize(args.need)

    ts = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z")
    line = f"- {ts} — {args.agent} — DID: {did} / NEXT: {next_step} / NEED: {need}\n"

    if not BACKLOG.exists():
        raise SystemExit(f"BACKLOG not found: {BACKLOG}")

    with BACKLOG.open("a", encoding="utf-8") as f:
        f.write(line)

    print(line, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
