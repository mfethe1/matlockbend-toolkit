#!/usr/bin/env python3
"""Append a structured checkpoint entry to agent-coordination/BACKLOG.md.

Usage:
  ./agent_checkpoint.py --agent Macklemore --did "sent 10 emails" --next "monitor replies" --need "none"
  ./agent_checkpoint.py --agent Macklemore --did "..." --next "..." --path ./BACKLOG.md

This is intentionally simple (no deps) and safe (append-only).
"""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path
import os
import time

import fcntl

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
    ap.add_argument(
        "--path",
        default=str(BACKLOG),
        help="Path to append to (default: agent-coordination/BACKLOG.md)",
    )
    ap.add_argument(
        "--lock-timeout-seconds",
        type=float,
        default=5.0,
        help="How long to wait for an exclusive lock before failing (default: 5s)",
    )
    args = ap.parse_args()

    # Sanitize inputs
    did = sanitize(args.did)
    next_step = sanitize(args.next)
    need = sanitize(args.need)

    ts = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z")
    line = f"- {ts} — {args.agent} — DID: {did} / NEXT: {next_step} / NEED: {need}\n"

    out_path = Path(args.path).expanduser().resolve()
    if not out_path.exists():
        raise SystemExit(f"Output file not found: {out_path}")

    # Best-effort cross-process locking to prevent interleaved writes when multiple
    # agents append simultaneously.
    deadline = time.time() + float(args.lock_timeout_seconds)

    with out_path.open("a", encoding="utf-8") as f:
        while True:
            try:
                fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.time() > deadline:
                    raise SystemExit(
                        f"Timed out waiting for lock on {out_path} after {args.lock_timeout_seconds}s"
                    )
                time.sleep(0.05)

        f.write(line)
        f.flush()
        os.fsync(f.fileno())
        fcntl.flock(f.fileno(), fcntl.LOCK_UN)

    print(line, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
