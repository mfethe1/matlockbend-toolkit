#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

VALID_STATUSES = {"queued", "running", "blocked", "completed", "failed", "archived"}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def ensure_dirs(root: Path) -> tuple[Path, Path, Path]:
    queue_dir = root / "autoresearch" / "queue"
    ledger_dir = root / "autoresearch" / "ledger"
    reports_dir = root / "reports" / "autoresearch"
    for path in (queue_dir, ledger_dir, reports_dir):
        path.mkdir(parents=True, exist_ok=True)
    return queue_dir, ledger_dir, reports_dir


def append_ledger(ledger_file: Path, event: dict) -> None:
    with ledger_file.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event) + "\n")


def load_manifest(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def save_manifest(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def command_init(args: argparse.Namespace) -> int:
    root = Path(args.root).expanduser().resolve()
    queue_dir, ledger_dir, _ = ensure_dirs(root)
    ledger_file = ledger_dir / "experiments.jsonl"
    if not ledger_file.exists():
        ledger_file.write_text("", encoding="utf-8")
    readme = queue_dir / "README.md"
    if not readme.exists():
        readme.write_text("Queue manifests live here. One JSON file per target.\n", encoding="utf-8")
    print(str(queue_dir))
    return 0


def command_enqueue(args: argparse.Namespace) -> int:
    root = Path(args.root).expanduser().resolve()
    queue_dir, ledger_dir, _ = ensure_dirs(root)
    ledger_file = ledger_dir / "experiments.jsonl"
    manifest = load_manifest(Path(args.manifest).expanduser().resolve())
    manifest.setdefault("status", "queued")
    manifest.setdefault("requested_at", now_iso())
    manifest.setdefault("concurrency_group", "gpu-autoresearch")
    manifest.setdefault("max_parallel", 2)
    target_id = manifest["target_id"]
    out_path = queue_dir / f"{target_id}.json"
    save_manifest(out_path, manifest)
    append_ledger(ledger_file, {
        "timestamp": now_iso(),
        "target_id": target_id,
        "status": manifest["status"],
        "stage": "enqueue",
        "owner": args.owner,
        "summary": "Target enqueued",
        "evidence": [],
        "backlog_items": []
    })
    print(str(out_path))
    return 0


def command_update(args: argparse.Namespace) -> int:
    root = Path(args.root).expanduser().resolve()
    queue_dir, ledger_dir, _ = ensure_dirs(root)
    ledger_file = ledger_dir / "experiments.jsonl"
    manifest_path = queue_dir / f"{args.target_id}.json"
    if not manifest_path.exists():
        raise SystemExit(f"missing manifest: {manifest_path}")
    manifest = load_manifest(manifest_path)
    if args.status not in VALID_STATUSES:
        raise SystemExit(f"invalid status: {args.status}")
    manifest["status"] = args.status
    manifest["updated_at"] = now_iso()
    if args.report_path:
        manifest.setdefault("outputs", {})["report_path"] = args.report_path
    save_manifest(manifest_path, manifest)
    append_ledger(ledger_file, {
        "timestamp": now_iso(),
        "target_id": args.target_id,
        "status": args.status,
        "stage": args.stage,
        "owner": args.owner,
        "summary": args.summary,
        "evidence": [args.report_path] if args.report_path else [],
        "backlog_items": args.backlog_items.split(",") if args.backlog_items else []
    })
    print(str(manifest_path))
    return 0


def command_next(args: argparse.Namespace) -> int:
    root = Path(args.root).expanduser().resolve()
    queue_dir, _, _ = ensure_dirs(root)
    manifests = []
    for path in sorted(queue_dir.glob("*.json")):
        data = load_manifest(path)
        manifests.append((data.get("priority", 0), data.get("requested_at", ""), path, data))
    queued = [item for item in manifests if item[3].get("status") == "queued"]
    queued.sort(key=lambda x: (-int(x[0]), x[1]))
    limit = args.limit or 2
    selected = [item[3] for item in queued[:limit]]
    print(json.dumps(selected, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Manage autoresearch queue and experiment ledger")
    p.add_argument("--root", default=".", help="Workspace or repo root")
    sub = p.add_subparsers(dest="cmd", required=True)

    init_p = sub.add_parser("init")
    init_p.set_defaults(func=command_init)

    enqueue_p = sub.add_parser("enqueue")
    enqueue_p.add_argument("--manifest", required=True)
    enqueue_p.add_argument("--owner", default="unassigned")
    enqueue_p.set_defaults(func=command_enqueue)

    update_p = sub.add_parser("update")
    update_p.add_argument("--target-id", required=True)
    update_p.add_argument("--status", required=True)
    update_p.add_argument("--stage", default="update")
    update_p.add_argument("--owner", default="unassigned")
    update_p.add_argument("--summary", default="")
    update_p.add_argument("--report-path", default="")
    update_p.add_argument("--backlog-items", default="")
    update_p.set_defaults(func=command_update)

    next_p = sub.add_parser("next")
    next_p.add_argument("--limit", type=int, default=2)
    next_p.set_defaults(func=command_next)
    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
