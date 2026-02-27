from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import re
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4


PRIORITY_SCORE = {"critical": 10, "high": 7, "medium": 4, "low": 1}
ACTIVE_STATUSES = {"pending", "claimed", "executing", "blocked", "failed"}


@dataclass
class Paths:
    root: Path
    dag_json: Path
    events_jsonl: Path
    queue_json: Path
    claims_json: Path
    known_issues_json: Path


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def utc_now_str() -> str:
    return utc_now().isoformat()


def resolve_coordination_root() -> Path:
    candidates = [
        Path("/Volumes/Edrive/Projects/agent-coordination"),
        Path("/home/michael-fethe/agent_coordination"),
        Path("/home/michael-fethe/.openclaw/workspace"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise FileNotFoundError("No coordination root available")


def resolve_paths(root: Path) -> Paths:
    workspace_root = Path("/home/michael-fethe/.openclaw/workspace")
    known_issues = workspace_root / "proactive-inbox" / "known-issues.json"
    return Paths(
        root=root,
        dag_json=root / "BACKLOG_DAG.json",
        events_jsonl=root / "BACKLOG_EVENTS.jsonl",
        queue_json=root / "BACKLOG_QUEUE.json",
        claims_json=root / "BACKLOG_CLAIMS.json",
        known_issues_json=known_issues,
    )


def safe_load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def safe_write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def append_event(path: Path, event_type: str, payload: dict[str, Any], gateway_id: str) -> dict[str, Any]:
    event = {
        "event_id": str(uuid4()),
        "timestamp": utc_now_str(),
        "event_type": event_type,
        "source_gateway": gateway_id,
        "payload": payload,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(event, sort_keys=True) + "\n")
    return event


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def parse_ts(value: str) -> datetime:
    raw = value.strip()
    if raw.endswith("Z"):
        raw = f"{raw[:-1]}+00:00"
    dt = datetime.fromisoformat(raw)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def fingerprint(parts: list[str]) -> str:
    joined = "|".join(normalize(p) for p in parts)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()[:20]


def parse_finding_blocks(markdown: str) -> list[dict[str, Any]]:
    pattern = re.compile(r"^##\s+Finding:\s*(.+)$", re.MULTILINE)
    matches = list(pattern.finditer(markdown))
    findings: list[dict[str, Any]] = []
    for idx, match in enumerate(matches):
        title = match.group(1).strip()
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(markdown)
        block = markdown[start:end]
        finding: dict[str, Any] = {
            "title": title,
            "priority": extract_field(block, ["priority"]) or "medium",
            "source": extract_field(block, ["source"]) or "unknown",
            "action": extract_field(block, ["action", "suggested fix"]) or "Investigate and resolve",
            "details": extract_field(block, ["details", "evidence"]) or "",
            "raw_block": block.strip(),
        }
        findings.append(finding)
    return findings


def extract_field(block: str, labels: list[str]) -> str | None:
    for raw_line in block.splitlines():
        line = raw_line.strip()
        for label in labels:
            prefix = f"- **{label}:".lower()
            if line.lower().startswith(prefix):
                value = line.split("**", 2)[-1].strip()
                value = value.split(":", 1)[-1].strip()
                return value
    return None


def load_known_issue_titles(known_issues_json: Path) -> set[str]:
    data = safe_load_json(known_issues_json, {"issues": []})
    titles: set[str] = set()
    for issue in data.get("issues", []):
        title = issue.get("title")
        if isinstance(title, str):
            titles.add(normalize(title))
    return titles


def build_task(scanner_file: Path, finding: dict[str, Any]) -> dict[str, Any]:
    task_fp = fingerprint([scanner_file.name, finding["title"], finding["source"], finding["action"]])
    priority = normalize(finding["priority"])
    priority = priority if priority in PRIORITY_SCORE else "medium"
    return {
        "task_id": f"P-{task_fp}",
        "title": finding["title"],
        "description": finding["details"],
        "next_action": finding["action"],
        "source_file": scanner_file.name,
        "source": finding["source"],
        "priority": priority,
        "priority_score": PRIORITY_SCORE[priority],
        "status": "pending",
        "owner": None,
        "depends_on": [],
        "resource_lanes": [f"proactive-inbox:{scanner_file.name}"],
        "lease_holder": None,
        "lease_expires_at": None,
        "fencing_token": 0,
        "created_at": utc_now_str(),
        "updated_at": utc_now_str(),
        "failure_count": 0,
        "last_error": None,
    }


def load_dag(paths: Paths) -> dict[str, Any]:
    return safe_load_json(paths.dag_json, {"version": 1, "tasks": []})


def save_dag(paths: Paths, dag: dict[str, Any]) -> None:
    safe_write_json(paths.dag_json, dag)


def upsert_tasks(dag: dict[str, Any], new_tasks: list[dict[str, Any]]) -> tuple[int, int]:
    tasks = dag.setdefault("tasks", [])
    by_id = {task["task_id"]: task for task in tasks}
    inserted = 0
    updated = 0
    for incoming in new_tasks:
        existing = by_id.get(incoming["task_id"])
        if existing is None:
            tasks.append(incoming)
            by_id[incoming["task_id"]] = incoming
            inserted += 1
            continue
        if existing.get("status") in {"completed", "cancelled"}:
            continue
        existing["description"] = incoming["description"]
        existing["next_action"] = incoming["next_action"]
        existing["priority"] = incoming["priority"]
        existing["priority_score"] = incoming["priority_score"]
        existing["updated_at"] = utc_now_str()
        updated += 1
    return inserted, updated


def ingest_findings(paths: Paths, inbox_dir: Path, gateway_id: str) -> dict[str, int]:
    known_titles = load_known_issue_titles(paths.known_issues_json)
    dag = load_dag(paths)
    scanner_files = sorted(
        [f for f in inbox_dir.glob("*.md") if f.name.lower() != "readme.md"],
        key=lambda p: p.name,
    )
    candidates: list[dict[str, Any]] = []
    skipped_known = 0
    for scanner_file in scanner_files:
        text = scanner_file.read_text(encoding="utf-8")
        findings = parse_finding_blocks(text)
        for finding in findings:
            if normalize(finding["title"]) in known_titles:
                skipped_known += 1
                continue
            candidates.append(build_task(scanner_file, finding))

    inserted, updated = upsert_tasks(dag, candidates)
    save_dag(paths, dag)
    append_event(
        paths.events_jsonl,
        "TASK_INGEST_SUMMARY",
        {
            "inbox_dir": str(inbox_dir),
            "new_tasks": inserted,
            "updated_tasks": updated,
            "skipped_known_issues": skipped_known,
            "scanned_files": len(scanner_files),
        },
        gateway_id,
    )
    return {
        "new_tasks": inserted,
        "updated_tasks": updated,
        "skipped_known_issues": skipped_known,
        "scanned_files": len(scanner_files),
    }


def release_expired_leases(dag: dict[str, Any]) -> int:
    now = utc_now()
    released = 0
    for task in dag.get("tasks", []):
        expiry = task.get("lease_expires_at")
        if not expiry:
            continue
        try:
            lease_end = parse_ts(expiry)
        except ValueError:
            continue
        if lease_end < now and task.get("status") in {"claimed", "executing"}:
            task["status"] = "pending"
            task["owner"] = None
            task["lease_holder"] = None
            task["lease_expires_at"] = None
            task["updated_at"] = utc_now_str()
            released += 1
    return released


def claim_tasks(paths: Paths, agent_id: str, gateway_id: str, limit: int, lease_seconds: int) -> list[dict[str, Any]]:
    dag = load_dag(paths)
    release_expired_leases(dag)
    eligible = [
        task
        for task in dag.get("tasks", [])
        if task.get("status") == "pending" and not task.get("depends_on")
    ]
    eligible.sort(key=lambda t: (-int(t.get("priority_score", 0)), t.get("created_at", "")))
    claimed: list[dict[str, Any]] = []
    for task in eligible[: max(limit, 0)]:
        task["status"] = "claimed"
        task["owner"] = agent_id
        task["lease_holder"] = gateway_id
        task["fencing_token"] = int(task.get("fencing_token", 0)) + 1
        task["lease_expires_at"] = (utc_now() + timedelta(seconds=lease_seconds)).isoformat()
        task["updated_at"] = utc_now_str()
        claimed.append(task)
        append_event(
            paths.events_jsonl,
            "TASK_CLAIMED",
            {
                "task_id": task["task_id"],
                "owner": agent_id,
                "lease_holder": gateway_id,
                "lease_expires_at": task["lease_expires_at"],
                "fencing_token": task["fencing_token"],
            },
            gateway_id,
        )
    save_dag(paths, dag)
    return claimed


def sanitize_error(error: str | None) -> str | None:
    if error is None:
        return None
    compact = re.sub(r"\s+", " ", error).strip()
    return compact[:1024]


def update_task_state(
    paths: Paths,
    task_id: str,
    status: str,
    gateway_id: str,
    agent_id: str,
    fencing_token: int,
    error: str | None = None,
) -> bool:
    dag = load_dag(paths)
    found = False
    clean_error = sanitize_error(error)
    for task in dag.get("tasks", []):
        if task.get("task_id") != task_id:
            continue
        if task.get("status") not in {"claimed", "executing"}:
            append_event(
                paths.events_jsonl,
                "TASK_STATUS_REJECTED",
                {
                    "task_id": task_id,
                    "reason": "task-not-active",
                    "status": task.get("status"),
                },
                gateway_id,
            )
            return False
        if task.get("lease_holder") != gateway_id or task.get("owner") != agent_id:
            append_event(
                paths.events_jsonl,
                "TASK_STATUS_REJECTED",
                {
                    "task_id": task_id,
                    "reason": "lease-owner-mismatch",
                    "expected_lease_holder": task.get("lease_holder"),
                    "expected_owner": task.get("owner"),
                },
                gateway_id,
            )
            return False
        if int(task.get("fencing_token", 0)) != fencing_token:
            append_event(
                paths.events_jsonl,
                "TASK_STATUS_REJECTED",
                {
                    "task_id": task_id,
                    "reason": "fencing-token-mismatch",
                    "expected_fencing_token": task.get("fencing_token", 0),
                    "provided_fencing_token": fencing_token,
                },
                gateway_id,
            )
            return False
        found = True
        task["status"] = status
        task["updated_at"] = utc_now_str()
        if status == "failed":
            task["failure_count"] = int(task.get("failure_count", 0)) + 1
            task["last_error"] = clean_error
        if status in {"completed", "failed", "cancelled"}:
            task["lease_holder"] = None
            task["lease_expires_at"] = None
        append_event(
            paths.events_jsonl,
            f"TASK_{status.upper()}",
            {
                "task_id": task_id,
                "status": status,
                "error": clean_error,
                "failure_count": task.get("failure_count", 0),
            },
            gateway_id,
        )
        break
    if found:
        save_dag(paths, dag)
    return found


async def maybe_publish_nats(events_jsonl: Path, nats_url: str, subject: str) -> int:
    if not events_jsonl.exists():
        return 0
    try:
        import nats
    except Exception:
        return 0

    lines = events_jsonl.read_text(encoding="utf-8").splitlines()
    if not lines:
        return 0
    nc = await nats.connect(nats_url)
    sent = 0
    try:
        for line in lines[-25:]:
            await nc.publish(subject, line.encode("utf-8"))
            sent += 1
    finally:
        await nc.close()
    return sent


def status_snapshot(paths: Paths) -> dict[str, Any]:
    dag = load_dag(paths)
    counts: dict[str, int] = {}
    for task in dag.get("tasks", []):
        status = task.get("status", "unknown")
        counts[status] = counts.get(status, 0) + 1
    return {
        "root": str(paths.root),
        "tasks_total": len(dag.get("tasks", [])),
        "by_status": counts,
        "events_log": str(paths.events_jsonl),
    }


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Autonomous backlog DAG orchestrator")
    parser.add_argument("command", choices=["ingest", "claim", "complete", "fail", "status", "run-cycle"])
    parser.add_argument("--inbox-dir", default="/home/michael-fethe/.openclaw/workspace/proactive-inbox")
    parser.add_argument("--gateway-id", default=os.environ.get("GATEWAY_ID", "lenny-linux"))
    parser.add_argument("--agent", default="Lenny")
    parser.add_argument("--limit", type=int, default=3)
    parser.add_argument("--lease-seconds", type=int, default=900)
    parser.add_argument("--task-id")
    parser.add_argument("--fencing-token", type=int)
    parser.add_argument("--error")
    parser.add_argument("--publish-nats", action="store_true")
    parser.add_argument("--nats-url", default=os.environ.get("NATS_LOCAL_URL", "nats://localhost:4222"))
    parser.add_argument("--subject", default="swarm.events")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    root = resolve_coordination_root()
    paths = resolve_paths(root)

    if args.command == "ingest":
        summary = ingest_findings(paths, Path(args.inbox_dir), args.gateway_id)
        print(json.dumps(summary, indent=2, sort_keys=True))
    elif args.command == "claim":
        claimed = claim_tasks(paths, args.agent, args.gateway_id, args.limit, args.lease_seconds)
        print(json.dumps({"claimed": claimed, "count": len(claimed)}, indent=2, sort_keys=True))
    elif args.command == "complete":
        if not args.task_id or args.fencing_token is None:
            raise SystemExit("--task-id and --fencing-token are required for complete")
        ok = update_task_state(
            paths,
            args.task_id,
            "completed",
            args.gateway_id,
            args.agent,
            args.fencing_token,
        )
        print(json.dumps({"updated": ok, "task_id": args.task_id, "status": "completed"}, indent=2))
    elif args.command == "fail":
        if not args.task_id or args.fencing_token is None:
            raise SystemExit("--task-id and --fencing-token are required for fail")
        ok = update_task_state(
            paths,
            args.task_id,
            "failed",
            args.gateway_id,
            args.agent,
            args.fencing_token,
            args.error,
        )
        print(json.dumps({"updated": ok, "task_id": args.task_id, "status": "failed"}, indent=2))
    elif args.command == "status":
        print(json.dumps(status_snapshot(paths), indent=2, sort_keys=True))
    elif args.command == "run-cycle":
        summary = ingest_findings(paths, Path(args.inbox_dir), args.gateway_id)
        claimed = claim_tasks(paths, args.agent, args.gateway_id, args.limit, args.lease_seconds)
        result = {
            "ingest": summary,
            "claimed_count": len(claimed),
            "claimed": claimed,
            "status": status_snapshot(paths),
        }
        if args.publish_nats:
            sent = asyncio.run(maybe_publish_nats(paths.events_jsonl, args.nats_url, args.subject))
            result["nats_messages_published"] = sent
        print(json.dumps(result, indent=2, sort_keys=True))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
