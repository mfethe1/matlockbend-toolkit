#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import sqlite3
from pathlib import Path
from typing import Any

import requests

BASE = Path("artifacts/meeting_integration")
DB = BASE / "meeting_integration.db"
STATE = BASE / "state.json"
APPROVAL_QUEUE = BASE / "approval_queue.jsonl"


def now_utc() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def now_iso() -> str:
    return now_utc().isoformat()


def _ensure() -> None:
    BASE.mkdir(parents=True, exist_ok=True)
    if not STATE.exists():
        STATE.write_text(json.dumps({"last_poll_at": None, "last_handled_meeting_end": None}, indent=2))


def _conn() -> sqlite3.Connection:
    _ensure()
    c = sqlite3.connect(DB)
    c.execute("PRAGMA foreign_keys=ON")
    c.executescript(
        """
        CREATE TABLE IF NOT EXISTS meetings(
          id INTEGER PRIMARY KEY,
          meeting_id TEXT UNIQUE,
          title TEXT,
          start_at TEXT,
          end_at TEXT,
          external_attendees_json TEXT,
          transcript TEXT,
          summary TEXT,
          source TEXT,
          handled_at TEXT
        );
        CREATE TABLE IF NOT EXISTS crm_contacts(
          id INTEGER PRIMARY KEY,
          email TEXT UNIQUE,
          name TEXT,
          account TEXT
        );
        CREATE TABLE IF NOT EXISTS relationship_insights(
          id INTEGER PRIMARY KEY,
          meeting_id TEXT,
          contact_email TEXT,
          insight TEXT,
          refreshed_at TEXT
        );
        CREATE TABLE IF NOT EXISTS context_embeddings(
          id INTEGER PRIMARY KEY,
          meeting_id TEXT,
          chunk TEXT,
          embedding_json TEXT,
          created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS action_items(
          id INTEGER PRIMARY KEY,
          meeting_id TEXT,
          text TEXT,
          owner_email TEXT,
          owner_type TEXT,
          approved INTEGER DEFAULT 0,
          external_task_id TEXT,
          created_at TEXT
        );
        """
    )
    return c


def _load_state() -> dict[str, Any]:
    _ensure()
    return json.loads(STATE.read_text())


def _save_state(s: dict[str, Any]) -> None:
    STATE.write_text(json.dumps(s, indent=2))


def _biz_hours_local(dt_obj: dt.datetime) -> bool:
    # assume local machine timezone; 7am-5pm
    local = dt_obj.astimezone()
    return local.weekday() < 5 and 7 <= local.hour < 17


def _fake_calendar_today() -> list[dict[str, Any]]:
    # Placeholder: wire to gog/calendar API in phase 2
    p = BASE / "incoming_calendar.json"
    if p.exists():
        return json.loads(p.read_text())
    return []


def _meeting_client_fetch(since_iso: str | None, backfill_days: int | None = None) -> list[dict[str, Any]]:
    # Generic API stub + file fallback for deterministic local operation.
    # Env config for real API: MEETING_API_BASE, MEETING_API_TOKEN, MEETING_PROVIDER
    incoming = BASE / "incoming_meetings.json"
    if incoming.exists():
        rows = json.loads(incoming.read_text())
    else:
        rows = []

    if backfill_days is not None:
        cutoff = now_utc() - dt.timedelta(days=backfill_days)
        return [r for r in rows if dt.datetime.fromisoformat(r["end_at"].replace("Z", "+00:00")) >= cutoff]

    if since_iso:
        since = dt.datetime.fromisoformat(since_iso.replace("Z", "+00:00"))
        return [r for r in rows if dt.datetime.fromisoformat(r["end_at"].replace("Z", "+00:00")) > since]
    return rows


def _eligible_after_buffer(end_at: str, minutes: int = 20) -> bool:
    end = dt.datetime.fromisoformat(end_at.replace("Z", "+00:00"))
    return now_utc() >= end + dt.timedelta(minutes=minutes)


def _has_external_attendees(attendees: list[dict[str, Any]]) -> bool:
    for a in attendees:
        email = (a.get("email") or "").lower()
        if email and not email.endswith("@protelynx.ai"):
            return True
    return False


def _match_contacts(c: sqlite3.Connection, attendees: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for a in attendees:
        email = (a.get("email") or "").lower()
        if not email:
            continue
        row = c.execute("SELECT email,name,account FROM crm_contacts WHERE email=?", (email,)).fetchone()
        if row:
            out.append({"email": row[0], "name": row[1], "account": row[2], "matched": True})
        else:
            out.append({"email": email, "name": a.get("name", ""), "account": None, "matched": False})
    return out


def _llm_relationship_insight(meeting: dict[str, Any], contact: dict[str, Any]) -> str:
    # deterministic placeholder for LLM extraction
    summ = meeting.get("summary", "")
    title = meeting.get("title", "Meeting")
    return f"{title}: Relationship signal for {contact['email']} based on summary context: {summ[:180]}"


def _hash_embed(text: str, dims: int = 128) -> list[float]:
    h = hashlib.sha256(text.encode("utf-8")).digest()
    seed = int.from_bytes(h[:8], "big")
    vals = []
    x = seed
    for _ in range(dims):
        x = (1103515245 * x + 12345) % (2**31)
        vals.append((x / (2**31)) * 2 - 1)
    return vals


def _extract_action_items(meeting: dict[str, Any]) -> list[dict[str, Any]]:
    # Prefer provider action_items if present, fallback to simple transcript heuristic.
    if meeting.get("action_items"):
        return meeting["action_items"]
    out = []
    for ln in (meeting.get("transcript", "") or "").splitlines():
        low = ln.lower().strip()
        if low.startswith("action:") or low.startswith("todo:"):
            out.append({"text": ln.split(":", 1)[1].strip(), "owner_email": "", "owner_type": "unknown"})
    return out


def _owner_type(owner_email: str) -> str:
    if not owner_email:
        return "unknown"
    return "mine" if owner_email.lower().endswith("@protelynx.ai") else "other"


def _enqueue_approval(meeting_id: str, item_text: str, owner_email: str, owner_type: str) -> None:
    with APPROVAL_QUEUE.open("a", encoding="utf-8") as f:
        f.write(json.dumps({
            "timestamp": now_iso(),
            "meeting_id": meeting_id,
            "text": item_text,
            "owner_email": owner_email,
            "owner_type": owner_type,
            "status": "pending_approval",
        }) + "\n")


def _create_task_if_approved(system: str, text: str) -> str:
    # integration stub: wire todoist/linear API keys in phase 2
    if system == "todoist":
        return f"todoist_stub_{hashlib.md5(text.encode()).hexdigest()[:10]}"
    if system == "linear":
        return f"linear_stub_{hashlib.md5(text.encode()).hexdigest()[:10]}"
    return ""


def _process_meeting(c: sqlite3.Connection, meeting: dict[str, Any]) -> dict[str, Any]:
    mid = meeting["meeting_id"]
    attendees = meeting.get("attendees", [])

    c.execute(
        "INSERT OR IGNORE INTO meetings(meeting_id,title,start_at,end_at,external_attendees_json,transcript,summary,source,handled_at) VALUES(?,?,?,?,?,?,?,?,?)",
        (
            mid,
            meeting.get("title", ""),
            meeting.get("start_at"),
            meeting.get("end_at"),
            json.dumps(attendees),
            meeting.get("transcript", ""),
            meeting.get("summary", ""),
            meeting.get("source", "meeting_recorder"),
            now_iso(),
        ),
    )

    matches = _match_contacts(c, attendees)
    for m in matches:
        insight = _llm_relationship_insight(meeting, m)
        c.execute(
            "INSERT INTO relationship_insights(meeting_id,contact_email,insight,refreshed_at) VALUES(?,?,?,?)",
            (mid, m["email"], insight, now_iso()),
        )

    text_for_embedding = (meeting.get("summary", "") + "\n" + meeting.get("transcript", ""))[:3000]
    for chunk in [text_for_embedding[i:i+600] for i in range(0, len(text_for_embedding), 600) if text_for_embedding]:
        c.execute(
            "INSERT INTO context_embeddings(meeting_id,chunk,embedding_json,created_at) VALUES(?,?,?,?)",
            (mid, chunk, json.dumps(_hash_embed(chunk)), now_iso()),
        )

    action_items = _extract_action_items(meeting)
    queued = 0
    for ai in action_items:
        owner_email = (ai.get("owner_email") or "").lower()
        owner_type = _owner_type(owner_email)
        c.execute(
            "INSERT INTO action_items(meeting_id,text,owner_email,owner_type,created_at) VALUES(?,?,?,?,?)",
            (mid, ai.get("text", ""), owner_email, owner_type, now_iso()),
        )
        _enqueue_approval(mid, ai.get("text", ""), owner_email, owner_type)
        queued += 1

    c.commit()
    return {"meeting_id": mid, "contacts_matched": len([m for m in matches if m["matched"]]), "action_items_queued": queued}


def poll_mode(max_meetings: int | None = None) -> dict[str, Any]:
    c = _conn()
    st = _load_state()

    # Calendar-aware gate: only poll during business hours with external meetings that ended + buffer.
    if not _biz_hours_local(now_utc()):
        return {"ok": True, "skipped": "outside_business_hours"}

    calendar = _fake_calendar_today()
    external = [m for m in calendar if _has_external_attendees(m.get("attendees", []))]
    eligible_ids = {m.get("meeting_id") for m in external if _eligible_after_buffer(m.get("end_at", "1970-01-01T00:00:00Z"), 20)}
    if not eligible_ids:
        return {"ok": True, "skipped": "no_external_meetings_ready"}

    rows = _meeting_client_fetch(st.get("last_handled_meeting_end"))
    processed = []
    max_end = st.get("last_handled_meeting_end")
    for r in rows:
        if max_meetings is not None and len(processed) >= max_meetings:
            break
        if r.get("meeting_id") not in eligible_ids:
            continue
        if c.execute("SELECT 1 FROM meetings WHERE meeting_id=?", (r["meeting_id"],)).fetchone():
            continue
        processed.append(_process_meeting(c, r))
        if not max_end or r.get("end_at", "") > max_end:
            max_end = r.get("end_at")

    st["last_poll_at"] = now_iso()
    if max_end:
        st["last_handled_meeting_end"] = max_end
    _save_state(st)

    return {"ok": True, "mode": "poll", "processed": processed, "count": len(processed)}


def backfill_mode(days: int) -> dict[str, Any]:
    c = _conn()
    rows = _meeting_client_fetch(since_iso=None, backfill_days=days)
    processed = []
    for r in rows:
        if c.execute("SELECT 1 FROM meetings WHERE meeting_id=?", (r["meeting_id"],)).fetchone():
            continue
        processed.append(_process_meeting(c, r))
    return {"ok": True, "mode": "backfill", "days": days, "count": len(processed), "processed": processed}


def approve_action_item(action_item_id: int, task_system: str) -> dict[str, Any]:
    c = _conn()
    row = c.execute("SELECT text,approved FROM action_items WHERE id=?", (action_item_id,)).fetchone()
    if not row:
        return {"ok": False, "error": "action_item_not_found"}
    if row[1] == 1:
        return {"ok": True, "already_approved": True}
    task_id = _create_task_if_approved(task_system, row[0])
    c.execute("UPDATE action_items SET approved=1, external_task_id=? WHERE id=?", (task_id, action_item_id))
    c.commit()
    return {"ok": True, "action_item_id": action_item_id, "task_system": task_system, "external_task_id": task_id}


def seed_demo() -> dict[str, Any]:
    _ensure()
    sample_cal = [
        {
            "meeting_id": "m-001",
            "title": "Acme Intro Call",
            "start_at": (now_utc() - dt.timedelta(hours=2)).isoformat(),
            "end_at": (now_utc() - dt.timedelta(hours=1, minutes=30)).isoformat(),
            "attendees": [{"name": "Mike", "email": "michael.fethe@protelynx.ai"}, {"name": "Ava", "email": "ava@acme.com"}],
        }
    ]
    sample_meetings = [
        {
            "meeting_id": "m-001",
            "title": "Acme Intro Call",
            "start_at": sample_cal[0]["start_at"],
            "end_at": sample_cal[0]["end_at"],
            "attendees": sample_cal[0]["attendees"],
            "source": "fireflies",
            "summary": "Prospect interested in JiraFlow rollout next quarter; discussed pilot scope.",
            "transcript": "Action: Send pilot proposal by Friday\nAction: Ava to share team size and current tooling",
            "action_items": [
                {"text": "Send pilot proposal by Friday", "owner_email": "michael.fethe@protelynx.ai"},
                {"text": "Share team size and current tooling", "owner_email": "ava@acme.com"},
            ],
        }
    ]
    (BASE / "incoming_calendar.json").write_text(json.dumps(sample_cal, indent=2))
    (BASE / "incoming_meetings.json").write_text(json.dumps(sample_meetings, indent=2))

    c = _conn()
    c.execute("INSERT OR IGNORE INTO crm_contacts(email,name,account) VALUES(?,?,?)", ("ava@acme.com", "Ava", "Acme"))
    c.commit()
    return {"ok": True, "seeded": True}


def main() -> int:
    ap = argparse.ArgumentParser(description="Meeting recording integration")
    sub = ap.add_subparsers(dest="cmd", required=True)

    poll_parser = sub.add_parser("poll")
    poll_parser.add_argument("--max-meetings", type=int)
    bf = sub.add_parser("backfill")
    bf.add_argument("--days", type=int, default=90)

    apv = sub.add_parser("approve-action")
    apv.add_argument("--id", type=int, required=True)
    apv.add_argument("--task-system", choices=["todoist", "linear"], default="todoist")

    sub.add_parser("seed-demo")

    args = ap.parse_args()

    if args.cmd == "poll":
        out = poll_mode(args.max_meetings)
    elif args.cmd == "backfill":
        out = backfill_mode(args.days)
    elif args.cmd == "approve-action":
        out = approve_action_item(args.id, args.task_system)
    elif args.cmd == "seed-demo":
        out = seed_demo()
    else:
        out = {"ok": False}

    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
