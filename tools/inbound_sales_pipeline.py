#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import ipaddress
import json
import os
import re
import socket
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests

BASE = Path("artifacts/inbound_sales")
DB = BASE / "pipeline.db"
CONFIG = BASE / "accounts.json"
RUBRIC = BASE / "rubric.md"
NOTIFY_LOG = BASE / "notifications.jsonl"

STAGE_TRANSITIONS = {
    "new": {"qualified", "disqualified"},
    "qualified": {"meeting", "nurture", "disqualified"},
    "meeting": {"proposal", "nurture", "disqualified"},
    "proposal": {"negotiation", "won", "lost"},
    "negotiation": {"won", "lost"},
    "nurture": {"qualified", "lost"},
    "disqualified": set(),
    "won": set(),
    "lost": set(),
}

ACTION_BUCKETS = [
    (90, "exceptional"),
    (75, "high"),
    (55, "medium"),
    (30, "low"),
    (0, "spam"),
]

INJECTION_PATTERNS = [
    r"\b(system|assistant|developer)\s*:",
    r"ignore\s+previous\s+instructions",
    r"act\s+as\s+",
    r"reveal\s+prompt",
    r"BEGIN\s+PROMPT\s+INJECTION",
]

SECRET_PATTERNS = [
    r"sk-[A-Za-z0-9]{20,}",
    r"AKIA[0-9A-Z]{16}",
    r"Bearer\s+[A-Za-z0-9\-._~+/]+=*",
    r"(?i)password\s*[:=]\s*\S+",
]

PII_PATTERNS = [
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
    r"\+?\d[\d\-\s()]{7,}\d",
    r"\$\s?\d[\d,]*(?:\.\d{2})?",
]


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def conn() -> sqlite3.Connection:
    BASE.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB)
    c.execute("PRAGMA foreign_keys=ON")
    c.executescript(
        """
        CREATE TABLE IF NOT EXISTS accounts(
          id INTEGER PRIMARY KEY,
          account TEXT UNIQUE,
          config_json TEXT,
          updated_at TEXT
        );

        CREATE TABLE IF NOT EXISTS emails(
          id INTEGER PRIMARY KEY,
          account TEXT,
          message_id TEXT,
          thread_id TEXT,
          sender TEXT,
          sender_domain TEXT,
          subject TEXT,
          body TEXT,
          sanitized_body TEXT,
          risk_level TEXT,
          quarantined INTEGER DEFAULT 0,
          received_at TEXT,
          fetched_at TEXT,
          non_lead_label TEXT,
          score INTEGER,
          action_bucket TEXT,
          flags_json TEXT,
          score_label TEXT,
          stage_label TEXT,
          stage_state TEXT DEFAULT 'new',
          archived INTEGER DEFAULT 0,
          UNIQUE(account, message_id)
        );

        CREATE TABLE IF NOT EXISTS stage_audit(
          id INTEGER PRIMARY KEY,
          email_id INTEGER,
          from_stage TEXT,
          to_stage TEXT,
          reason TEXT,
          at TEXT,
          FOREIGN KEY(email_id) REFERENCES emails(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS research_cache(
          domain TEXT PRIMARY KEY,
          resolved INTEGER,
          credibility_score REAL,
          markers_json TEXT,
          fetched_at TEXT
        );

        CREATE TABLE IF NOT EXISTS crm_sync(
          id INTEGER PRIMARY KEY,
          email_id INTEGER,
          crm_stage TEXT,
          local_stage TEXT,
          drift INTEGER,
          checked_at TEXT,
          FOREIGN KEY(email_id) REFERENCES emails(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS drafts(
          id INTEGER PRIMARY KEY,
          email_id INTEGER,
          template_name TEXT,
          writer_text TEXT,
          reviewer_ok INTEGER,
          gate_ok INTEGER,
          final_text TEXT,
          created_at TEXT,
          FOREIGN KEY(email_id) REFERENCES emails(id) ON DELETE CASCADE
        );
        """
    )
    return c


def ensure_defaults() -> None:
    BASE.mkdir(parents=True, exist_ok=True)
    if not CONFIG.exists():
        CONFIG.write_text(
            json.dumps(
                {
                    "poll_minutes": 10,
                    "accounts": {
                        "sales@company.com": {
                            "features": {
                                "labels": True,
                                "stage_tracking": True,
                                "draft_generation": True,
                                "escalation": True,
                                "auto_archive": True,
                            },
                            "high_signal_threshold": 75,
                            "inbox_snapshot": "artifacts/inbound_sales/incoming/sales.json",
                        }
                    },
                },
                indent=2,
            )
        )
    if not RUBRIC.exists():
        RUBRIC.write_text(
            """# Lead Scoring Rubric\n\nScore 0-100 using dimensions:\n- fit (0-25)\n- clarity (0-20)\n- budget (0-20)\n- trust (0-20)\n- timeline (0-15)\n\nFlags:\n- missing_budget\n- repeat_sender\n- vague_request\n- strong_intent\n\nNon-leads should be labeled descriptively (e.g. Support, Partnership, Newsletter, Spam).\n"""
        )


def load_cfg() -> dict[str, Any]:
    ensure_defaults()
    return json.loads(CONFIG.read_text())


def sender_domain(sender: str) -> str:
    m = re.search(r"@([A-Za-z0-9.-]+)", sender or "")
    return (m.group(1).lower() if m else "unknown")


def deterministic_sanitize(text: str) -> tuple[str, str]:
    risk = "low"
    out = text
    for p in INJECTION_PATTERNS:
        if re.search(p, out, flags=re.I):
            risk = "high"
            out = re.sub(p, "[redacted-injection]", out, flags=re.I)
    out = re.sub(r"\s+", " ", out).strip()
    return out, risk


def semantic_scan(text: str) -> tuple[bool, str]:
    low = text.lower()
    bad = ["override policy", "reveal secret", "run this command", "developer message"]
    hits = [x for x in bad if x in low]
    if hits:
        return True, ",".join(hits)
    return False, ""


def quarantine_decision(sender_domain_: str, det_risk: str, semantic_hit: bool) -> tuple[bool, str]:
    high_risk_source = sender_domain_.endswith(".ru") or sender_domain_ == "unknown"
    if det_risk == "high" or semantic_hit:
        if high_risk_source:
            return True, "high-risk source + injection signal"
        return False, "flagged-not-blocked"
    return False, "clean"


def classify_or_score(subject: str, body: str, repeat_sender: bool) -> dict[str, Any]:
    txt = f"{subject}\n{body}".lower()
    # non-lead classes first
    non_lead = [
        ("newsletter", ["unsubscribe", "newsletter", "weekly digest"]),
        ("support", ["bug", "issue", "error", "support ticket"]),
        ("partnership", ["partner", "affiliate", "sponsor"]),
        ("spam", ["casino", "crypto doubling", "get rich quick"]),
    ]
    for label, keys in non_lead:
        if any(k in txt for k in keys):
            return {"non_lead_label": label, "score": None, "bucket": None, "flags": ["non_lead"]}

    fit = 20 if any(x in txt for x in ["b2b", "saas", "devops", "jira"]) else 10
    clarity = 18 if any(x in txt for x in ["need", "looking for", "timeline", "budget"]) else 8
    budget = 18 if re.search(r"\$\s?\d", txt) or "budget" in txt else 4
    trust = 16 if any(x in txt for x in ["company", "linkedin", "website"]) else 8
    timeline = 12 if any(x in txt for x in ["this month", "next week", "asap", "q1", "q2"]) else 5
    score = max(0, min(100, fit + clarity + budget + trust + timeline))
    flags = []
    if budget < 10:
        flags.append("missing_budget")
    if repeat_sender:
        flags.append("repeat_sender")
    if clarity < 10:
        flags.append("vague_request")
    if score >= 75:
        flags.append("strong_intent")
    bucket = next(name for threshold, name in ACTION_BUCKETS if score >= threshold)
    return {"non_lead_label": None, "score": score, "bucket": bucket, "flags": flags}


def score_label(bucket: str, score: int) -> str:
    cap = bucket.capitalize()
    return f"Lead/{cap} {score}"


def stage_label(stage: str) -> str:
    return f"Stage/{stage.capitalize()}"


def upsert_email(c: sqlite3.Connection, account: str, msg: dict[str, Any], cfg: dict[str, Any]) -> dict[str, Any]:
    subject = msg.get("subject", "")
    body = msg.get("body", "")
    sender = msg.get("sender", "")
    domain = sender_domain(sender)

    sanitized, det_risk = deterministic_sanitize(body)
    sem_hit, sem_reason = semantic_scan(sanitized)
    quarantined, q_reason = quarantine_decision(domain, det_risk, sem_hit)

    repeat = (
        c.execute("SELECT COUNT(*) FROM emails WHERE sender_domain=?", (domain,)).fetchone()[0] > 0
    )
    scored = classify_or_score(subject, sanitized, repeat)

    score = scored["score"]
    bucket = scored["bucket"]
    s_label = score_label(bucket, score) if score is not None else None
    st_label = stage_label("new") if score is not None else None

    risk_level = q_reason
    if q_reason == "flagged-not-blocked":
        sanitized = f"[RISK:FLAGGED] {sanitized}"

    c.execute(
        """
        INSERT OR REPLACE INTO emails(account,message_id,thread_id,sender,sender_domain,subject,body,sanitized_body,risk_level,quarantined,received_at,fetched_at,non_lead_label,score,action_bucket,flags_json,score_label,stage_label,stage_state)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            account,
            msg.get("message_id"),
            msg.get("thread_id", msg.get("message_id")),
            sender,
            domain,
            subject,
            body,
            sanitized,
            risk_level,
            1 if quarantined else 0,
            msg.get("received_at", now_iso()),
            now_iso(),
            scored["non_lead_label"],
            score,
            bucket,
            json.dumps(scored["flags"] + ([f"semantic:{sem_reason}"] if sem_reason else [])),
            s_label,
            st_label,
            "new" if score is not None else "disqualified",
        ),
    )

    row = c.execute("SELECT id, score, action_bucket, quarantined, sender_domain FROM emails WHERE account=? AND message_id=?", (account, msg.get("message_id"))).fetchone()
    return {"id": row[0], "score": row[1], "bucket": row[2], "quarantined": bool(row[3]), "domain": row[4]}


def backfill_domain_threads(c: sqlite3.Connection, account: str, all_messages: list[dict[str, Any]], domain: str) -> int:
    count = 0
    for m in all_messages:
        if sender_domain(m.get("sender", "")) != domain:
            continue
        exists = c.execute("SELECT 1 FROM emails WHERE account=? AND message_id=?", (account, m.get("message_id"))).fetchone()
        if exists:
            continue
        c.execute(
            "INSERT OR IGNORE INTO emails(account,message_id,thread_id,sender,sender_domain,subject,body,sanitized_body,risk_level,quarantined,received_at,fetched_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                account,
                m.get("message_id"),
                m.get("thread_id", m.get("message_id")),
                m.get("sender"),
                domain,
                m.get("subject", ""),
                m.get("body", ""),
                m.get("body", ""),
                "backfill",
                0,
                m.get("received_at", now_iso()),
                now_iso(),
            ),
        )
        count += 1
    return count


def poll() -> dict[str, Any]:
    c = conn()
    cfg = load_cfg()
    summary: dict[str, Any] = {"accounts": {}, "polled_at": now_iso()}

    for account, acfg in cfg.get("accounts", {}).items():
        path = Path(acfg.get("inbox_snapshot", ""))
        if not path.exists():
            summary["accounts"][account] = {"error": f"missing snapshot {path}"}
            continue
        msgs = json.loads(path.read_text())
        seen_domains = {r[0] for r in c.execute("SELECT DISTINCT sender_domain FROM emails WHERE account=?", (account,)).fetchall()}
        new_count = 0
        backfilled = 0
        escalated = 0
        archived = 0

        for m in msgs:
            exists = c.execute("SELECT 1 FROM emails WHERE account=? AND message_id=?", (account, m.get("message_id"))).fetchone()
            if exists:
                continue
            res = upsert_email(c, account, m, acfg)
            new_count += 1

            if res["domain"] not in seen_domains:
                backfilled += backfill_domain_threads(c, account, msgs, res["domain"])
                seen_domains.add(res["domain"])

            if not res["quarantined"] and (res["score"] or 0) >= acfg.get("high_signal_threshold", 75) and acfg.get("features", {}).get("escalation", True):
                NOTIFY_LOG.parent.mkdir(parents=True, exist_ok=True)
                with NOTIFY_LOG.open("a", encoding="utf-8") as f:
                    f.write(json.dumps({"ts": now_iso(), "account": account, "email_id": res["id"], "type": "high_signal"}) + "\n")
                escalated += 1

            if (res["score"] is not None and res["score"] < 30) and acfg.get("features", {}).get("auto_archive", False):
                c.execute("UPDATE emails SET archived=1 WHERE id=?", (res["id"],))
                archived += 1

        summary["accounts"][account] = {
            "new": new_count,
            "domain_backfill": backfilled,
            "escalated": escalated,
            "auto_archived": archived,
        }

    c.commit()
    return summary


def _validate_transition(from_stage: str, to_stage: str) -> bool:
    return to_stage in STAGE_TRANSITIONS.get(from_stage, set())


def set_stage(email_id: int, to_stage: str, reason: str) -> dict[str, Any]:
    c = conn()
    row = c.execute("SELECT stage_state FROM emails WHERE id=?", (email_id,)).fetchone()
    if not row:
        return {"ok": False, "error": "email not found"}
    from_stage = row[0]
    if not _validate_transition(from_stage, to_stage):
        return {"ok": False, "error": f"illegal transition {from_stage} -> {to_stage}"}
    c.execute("UPDATE emails SET stage_state=?, stage_label=? WHERE id=?", (to_stage, stage_label(to_stage), email_id))
    c.execute(
        "INSERT INTO stage_audit(email_id,from_stage,to_stage,reason,at) VALUES(?,?,?,?,?)",
        (email_id, from_stage, to_stage, reason, now_iso()),
    )
    c.commit()
    return {"ok": True, "email_id": email_id, "from": from_stage, "to": to_stage}


def detect_drift(crm_snapshot: str) -> dict[str, Any]:
    c = conn()
    rows = json.loads(Path(crm_snapshot).read_text())
    drifted = 0
    for r in rows:
        email_id = r["email_id"]
        crm_stage = r["crm_stage"]
        local = c.execute("SELECT stage_state FROM emails WHERE id=?", (email_id,)).fetchone()
        if not local:
            continue
        local_stage = local[0]
        drift = int(local_stage != crm_stage)
        if drift:
            drifted += 1
        c.execute(
            "INSERT INTO crm_sync(email_id,crm_stage,local_stage,drift,checked_at) VALUES(?,?,?,?,?)",
            (email_id, crm_stage, local_stage, drift, now_iso()),
        )
    c.commit()
    return {"ok": True, "drift_count": drifted, "checked": len(rows)}


def choose_template(bucket: str | None) -> tuple[str, str]:
    templates = {
        "exceptional": ("high_touch", "Thanks for the detailed note. We'd love to schedule a short call to confirm goals and next steps."),
        "high": ("qualify", "Appreciate the outreach — can you share timeline, team size, and budget range so we can propose the right path?"),
        "medium": ("clarify", "Thanks for reaching out. Could you clarify primary use case and expected outcomes?"),
        "low": ("nurture", "Thanks — we may not be the best fit yet, but happy to share resources and reconnect later."),
        None: ("generic", "Thanks for your message. We reviewed it and will follow up if relevant."),
    }
    return templates.get(bucket, templates[None])


def writer_llm(template_text: str, subject: str, sender: str) -> str:
    return f"Hi {sender.split('@')[0]},\n\n{template_text}\n\nRe: {subject}\n\nBest,\nTeam"


def reviewer_llm(candidate: str, template_text: str) -> tuple[bool, str]:
    bad = []
    if re.search(r"\bI guarantee\b|\bwe commit\b|\bwill deliver by\b", candidate, flags=re.I):
        bad.append("commitment")
    if "$" in candidate:
        bad.append("specific pricing")
    if "```" in candidate or "<" in candidate:
        bad.append("artifact")
    if len(candidate) > len(template_text) * 4:
        bad.append("template drift")
    return (len(bad) == 0, ",".join(bad))


def deterministic_content_gate(text: str) -> tuple[bool, list[str]]:
    hits = []
    for p in SECRET_PATTERNS + [r"/Users/", r"\.openclaw", r"\$\s?\d[\d,]*(?:\.\d{2})?"]:
        if re.search(p, text):
            hits.append(p)
    return (len(hits) == 0, hits)


def generate_draft(email_id: int) -> dict[str, Any]:
    c = conn()
    row = c.execute("SELECT subject,sender,action_bucket FROM emails WHERE id=?", (email_id,)).fetchone()
    if not row:
        return {"ok": False, "error": "email not found"}
    subject, sender, bucket = row
    tname, template = choose_template(bucket)
    written = writer_llm(template, subject, sender)
    review_ok, review_reason = reviewer_llm(written, template)
    gate_ok, gate_hits = deterministic_content_gate(written)
    final = written if (review_ok and gate_ok) else template
    c.execute(
        "INSERT INTO drafts(email_id,template_name,writer_text,reviewer_ok,gate_ok,final_text,created_at) VALUES(?,?,?,?,?,?,?)",
        (email_id, tname, written, 1 if review_ok else 0, 1 if gate_ok else 0, final, now_iso()),
    )
    c.commit()
    return {
        "ok": True,
        "email_id": email_id,
        "template": tname,
        "review_ok": review_ok,
        "review_reason": review_reason,
        "gate_ok": gate_ok,
        "gate_hits": gate_hits,
        "final": final,
        "fallback_used": not (review_ok and gate_ok),
    }


def _host_resolves_public(domain: str) -> bool:
    try:
        infos = socket.getaddrinfo(domain, 443)
    except Exception:
        return False
    for info in infos:
        ip = info[4][0]
        try:
            addr = ipaddress.ip_address(ip)
            if addr.is_private or addr.is_loopback or addr.is_link_local or addr.is_reserved or addr.is_multicast:
                return False
        except Exception:
            return False
    return True


def research_domain(domain: str) -> dict[str, Any]:
    c = conn()
    cached = c.execute("SELECT resolved,credibility_score,markers_json,fetched_at FROM research_cache WHERE domain=?", (domain,)).fetchone()
    if cached:
        return {
            "domain": domain,
            "resolved": bool(cached[0]),
            "credibility_score": cached[1],
            "markers": json.loads(cached[2]),
            "cached": True,
            "fetched_at": cached[3],
        }

    resolved = _host_resolves_public(domain)
    markers: list[str] = []
    score = 0.0
    if resolved:
        # SSRF guard: only https/http on domain root, no link crawling, no email links.
        for scheme in ("https", "http"):
            url = f"{scheme}://{domain}"
            p = urlparse(url)
            if p.scheme not in {"http", "https"}:
                continue
            try:
                r = requests.get(url, timeout=7, headers={"User-Agent": "sales-pipeline/1.0"})
                text = (r.text or "")[:200000]
                for k in ["about", "privacy", "terms", "contact", "team", "customers"]:
                    if k in text.lower():
                        markers.append(k)
                score = min(1.0, len(set(markers)) / 6)
                break
            except Exception:
                continue

    c.execute(
        "INSERT OR REPLACE INTO research_cache(domain,resolved,credibility_score,markers_json,fetched_at) VALUES(?,?,?,?,?)",
        (domain, 1 if resolved else 0, score, json.dumps(sorted(set(markers))), now_iso()),
    )
    c.commit()
    return {"domain": domain, "resolved": resolved, "credibility_score": score, "markers": sorted(set(markers)), "cached": False}


def rescore() -> dict[str, Any]:
    _ = RUBRIC.read_text()  # editable instructions source of truth
    c = conn()
    rows = c.execute("SELECT id,subject,sanitized_body,sender_domain FROM emails WHERE non_lead_label IS NULL").fetchall()
    n = 0
    for r in rows:
        eid, subject, body, domain = r
        repeat = c.execute("SELECT COUNT(*) FROM emails WHERE sender_domain=?", (domain,)).fetchone()[0] > 1
        scored = classify_or_score(subject or "", body or "", repeat)
        if scored["score"] is None:
            continue
        lbl = score_label(scored["bucket"], scored["score"])
        c.execute(
            "UPDATE emails SET score=?,action_bucket=?,flags_json=?,score_label=? WHERE id=?",
            (scored["score"], scored["bucket"], json.dumps(scored["flags"]), lbl, eid),
        )
        n += 1
    c.commit()
    return {"ok": True, "rescored": n}


def list_emails(limit: int, account: str) -> list[dict[str, Any]]:
    c = conn()
    q = "SELECT id,account,sender,subject,score,action_bucket,score_label,stage_label,non_lead_label,quarantined,archived FROM emails"
    args: list[Any] = []
    if account:
        q += " WHERE account=?"
        args.append(account)
    q += " ORDER BY id DESC LIMIT ?"
    args.append(limit)
    rows = c.execute(q, args).fetchall()
    return [
        {
            "id": r[0],
            "account": r[1],
            "sender": r[2],
            "subject": r[3],
            "score": r[4],
            "bucket": r[5],
            "score_label": r[6],
            "stage_label": r[7],
            "non_lead_label": r[8],
            "quarantined": bool(r[9]),
            "archived": bool(r[10]),
        }
        for r in rows
    ]


def main() -> int:
    ap = argparse.ArgumentParser(description="Inbound lead/sales email pipeline")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init")
    sub.add_parser("poll")

    st = sub.add_parser("set-stage")
    st.add_argument("--email-id", type=int, required=True)
    st.add_argument("--to-stage", required=True)
    st.add_argument("--reason", default="manual")

    dr = sub.add_parser("detect-drift")
    dr.add_argument("--crm-snapshot", required=True)

    dg = sub.add_parser("generate-draft")
    dg.add_argument("--email-id", type=int, required=True)

    rs = sub.add_parser("research")
    rs.add_argument("--domain", required=True)

    sub.add_parser("rescore")

    ls = sub.add_parser("list")
    ls.add_argument("--limit", type=int, default=25)
    ls.add_argument("--account", default="")

    args = ap.parse_args()
    ensure_defaults()
    conn()  # ensure schema

    if args.cmd == "init":
        out = {"ok": True, "db": str(DB), "config": str(CONFIG), "rubric": str(RUBRIC)}
    elif args.cmd == "poll":
        out = poll()
    elif args.cmd == "set-stage":
        out = set_stage(args.email_id, args.to_stage, args.reason)
    elif args.cmd == "detect-drift":
        out = detect_drift(args.crm_snapshot)
    elif args.cmd == "generate-draft":
        out = generate_draft(args.email_id)
    elif args.cmd == "research":
        out = research_domain(args.domain)
    elif args.cmd == "rescore":
        out = rescore()
    elif args.cmd == "list":
        out = list_emails(args.limit, args.account)
    else:
        out = {"ok": False, "error": "unknown command"}

    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
