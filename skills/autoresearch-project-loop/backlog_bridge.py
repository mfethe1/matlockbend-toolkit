#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def slug_to_prefix(slug: str) -> str:
    return ''.join(ch if ch.isalnum() else '-' for ch in slug.upper()).strip('-')[:18] or 'AUTO'


def main() -> int:
    p = argparse.ArgumentParser(description="Bridge autoresearch findings into BACKLOG_AUTO.md")
    p.add_argument("--manifest", required=True, help="Path to queue manifest JSON")
    p.add_argument("--backlog", default="BACKLOG_AUTO.md", help="Path to backlog markdown file")
    p.add_argument("--title", required=True, help="Backlog item title")
    p.add_argument("--owner", default="unassigned", help="Owner")
    p.add_argument("--priority", default="P1", help="Priority label")
    p.add_argument("--evidence", default="", help="Evidence path or note")
    p.add_argument("--next-action", default="Review and schedule implementation", help="Next action text")
    args = p.parse_args()

    manifest_path = Path(args.manifest).expanduser().resolve()
    backlog_path = Path(args.backlog).expanduser().resolve()
    manifest = load_json(manifest_path)
    target_id = manifest.get("target_id", "target")
    item_id = f"{slug_to_prefix(target_id)}-{int(datetime.now(timezone.utc).timestamp())}"

    if backlog_path.exists():
        existing = backlog_path.read_text(encoding="utf-8")
    else:
        existing = "# BACKLOG_AUTO.md — Auto Research Execution Backlog\n\n"

    section_header = "## Auto Research Execution Queue"
    if section_header not in existing:
        existing = existing.rstrip() + f"\n\n{section_header}\n"

    entry = (
        f"- [ ] {item_id} [{args.priority}] {args.title}\n"
        f"  - Target: {target_id}\n"
        f"  - Owner: {args.owner}\n"
        f"  - Added: {now_iso()}\n"
        f"  - Evidence: {args.evidence or 'pending'}\n"
        f"  - Next: {args.next_action}\n"
    )

    backlog_path.write_text(existing.rstrip() + "\n" + entry + "\n", encoding="utf-8")
    print(item_id)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
