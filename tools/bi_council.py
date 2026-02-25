#!/usr/bin/env python3
from __future__ import annotations

import argparse
import concurrent.futures as futures
import datetime as dt
import json
import os
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List

BASE = Path("artifacts/bi_council")
DB_CHAT = BASE / "team_chat.db"
DB_PM = BASE / "project_mgmt.db"
DB_CRM = BASE / "crm_sales.db"
DB_SOCIAL = BASE / "social_analytics.db"
DB_FIN = BASE / "financial.db"
DB_COUNCIL = BASE / "council.db"


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _conn(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(str(path))
    c.execute("PRAGMA foreign_keys=ON;")
    return c


def init_dbs() -> None:
    _conn(DB_CHAT).executescript(
        """
        CREATE TABLE IF NOT EXISTS chat_events(
          id INTEGER PRIMARY KEY,
          ts TEXT,
          channel TEXT,
          author TEXT,
          text TEXT,
          tags TEXT
        );
        """
    )
    _conn(DB_PM).executescript(
        """
        CREATE TABLE IF NOT EXISTS project_events(
          id INTEGER PRIMARY KEY,
          ts TEXT,
          project TEXT,
          status TEXT,
          payload_json TEXT,
          tags TEXT
        );
        """
    )
    _conn(DB_CRM).executescript(
        """
        CREATE TABLE IF NOT EXISTS crm_events(
          id INTEGER PRIMARY KEY,
          ts TEXT,
          account TEXT,
          stage TEXT,
          amount REAL,
          payload_json TEXT,
          tags TEXT
        );
        """
    )
    _conn(DB_SOCIAL).executescript(
        """
        CREATE TABLE IF NOT EXISTS social_events(
          id INTEGER PRIMARY KEY,
          ts TEXT,
          platform TEXT,
          metric TEXT,
          value REAL,
          payload_json TEXT,
          tags TEXT
        );
        """
    )
    _conn(DB_FIN).executescript(
        """
        CREATE TABLE IF NOT EXISTS financial_events(
          id INTEGER PRIMARY KEY,
          ts TEXT,
          category TEXT,
          amount REAL,
          currency TEXT,
          payload_json TEXT,
          tags TEXT
        );
        """
    )
    _conn(DB_COUNCIL).executescript(
        """
        CREATE TABLE IF NOT EXISTS runs(
          id INTEGER PRIMARY KEY,
          ts TEXT,
          model_expert TEXT,
          model_synth TEXT,
          context_json TEXT
        );
        CREATE TABLE IF NOT EXISTS expert_outputs(
          id INTEGER PRIMARY KEY,
          run_id INTEGER,
          expert TEXT,
          findings_json TEXT,
          FOREIGN KEY(run_id) REFERENCES runs(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS recommendations(
          id INTEGER PRIMARY KEY,
          run_id INTEGER,
          rank INTEGER,
          title TEXT,
          rationale TEXT,
          confidence REAL,
          status TEXT DEFAULT 'pending',
          feedback_note TEXT,
          created_at TEXT,
          FOREIGN KEY(run_id) REFERENCES runs(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_rec_status ON recommendations(status);
        """
    )


def _ingest_json_rows(db: Path, table: str, rows: List[Dict[str, Any]], mapping: Dict[str, str]) -> int:
    c = _conn(db)
    cols = list(mapping.values())
    ph = ",".join(["?"] * len(cols))
    sql = f"INSERT INTO {table}({','.join(cols)}) VALUES({ph})"
    n = 0
    for r in rows:
        vals = []
        for src, dst in mapping.items():
            if dst == "payload_json":
                vals.append(json.dumps(r))
            else:
                vals.append(r.get(src))
        c.execute(sql, vals)
        n += 1
    c.commit()
    return n


def sync_chat(input_json: str) -> dict:
    rows = json.loads(Path(input_json).read_text())
    n = _ingest_json_rows(
        DB_CHAT,
        "chat_events",
        rows,
        {"ts": "ts", "channel": "channel", "author": "author", "text": "text", "tags": "tags"},
    )
    return {"ok": True, "synced": n, "db": str(DB_CHAT)}


def sync_pm(input_json: str) -> dict:
    rows = json.loads(Path(input_json).read_text())
    n = _ingest_json_rows(
        DB_PM,
        "project_events",
        rows,
        {"ts": "ts", "project": "project", "status": "status", "_": "payload_json", "tags": "tags"},
    )
    return {"ok": True, "synced": n, "db": str(DB_PM)}


def sync_crm(input_json: str) -> dict:
    rows = json.loads(Path(input_json).read_text())
    n = _ingest_json_rows(
        DB_CRM,
        "crm_events",
        rows,
        {"ts": "ts", "account": "account", "stage": "stage", "amount": "amount", "_": "payload_json", "tags": "tags"},
    )
    return {"ok": True, "synced": n, "db": str(DB_CRM)}


def sync_social(input_json: str) -> dict:
    rows = json.loads(Path(input_json).read_text())
    n = _ingest_json_rows(
        DB_SOCIAL,
        "social_events",
        rows,
        {"ts": "ts", "platform": "platform", "metric": "metric", "value": "value", "_": "payload_json", "tags": "tags"},
    )
    return {"ok": True, "synced": n, "db": str(DB_SOCIAL)}


def sync_financial(input_json: str) -> dict:
    rows = json.loads(Path(input_json).read_text())
    n = _ingest_json_rows(
        DB_FIN,
        "financial_events",
        rows,
        {"ts": "ts", "category": "category", "amount": "amount", "currency": "currency", "_": "payload_json", "tags": "tags"},
    )
    return {"ok": True, "synced": n, "db": str(DB_FIN)}


def _top_signals(db: Path, table: str, col: str, limit: int = 8) -> List[dict]:
    if not db.exists():
        return []
    c = _conn(db)
    rows = c.execute(f"SELECT ts, {col}, tags FROM {table} ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [{"ts": r[0], "signal": r[1], "tags": r[2]} for r in rows]


@dataclass
class Expert:
    name: str
    sources: List[str]

    def analyze(self, bundle: Dict[str, Any], model: str) -> Dict[str, Any]:
        local = {k: bundle.get(k, []) for k in self.sources}
        findings = []
        for k, vals in local.items():
            findings.append(f"{k}: {len(vals)} recent signals")
        # deterministic recommendation skeleton (model-routed placeholder)
        rec = {
            "expert": self.name,
            "model": model,
            "finding": "; ".join(findings),
            "proposal": f"{self.name}: prioritize 1 experiment based on strongest trend in {', '.join(self.sources)}",
            "confidence": min(0.95, 0.55 + 0.05 * len(self.sources)),
        }
        return rec


EXPERTS = [
    Expert("GrowthStrategist", ["crm", "social", "chat"]),
    Expert("RevenueGuardian", ["crm", "financial"]),
    Expert("OperationsAnalyst", ["pm", "chat", "financial"]),
    Expert("ContentStrategist", ["social", "chat"]),
    Expert("MarketAnalyst", ["social", "crm"]),
    Expert("CFO", ["financial", "crm"]),
]


def collect_brief() -> Dict[str, Any]:
    return {
        "chat": _top_signals(DB_CHAT, "chat_events", "text"),
        "pm": _top_signals(DB_PM, "project_events", "status"),
        "crm": _top_signals(DB_CRM, "crm_events", "stage"),
        "social": _top_signals(DB_SOCIAL, "social_events", "metric"),
        "financial": _top_signals(DB_FIN, "financial_events", "category"),
        "cross_domain": {
            "ts": now_iso(),
            "note": "Cross-domain brief assembled from latest synced signals.",
        },
    }


def run_council(model_expert: str, model_synth: str) -> dict:
    init_dbs()
    bundle = collect_brief()

    with futures.ThreadPoolExecutor(max_workers=len(EXPERTS)) as pool:
        jobs = [pool.submit(e.analyze, bundle, model_expert) for e in EXPERTS]
        expert_out = [j.result() for j in jobs]

    # synthesis pass
    ranked = []
    for i, e in enumerate(sorted(expert_out, key=lambda x: x["confidence"], reverse=True), start=1):
        ranked.append(
            {
                "rank": i,
                "title": e["proposal"],
                "rationale": f"[{e['expert']}] {e['finding']} | synth_model={model_synth}",
                "confidence": e["confidence"],
            }
        )

    c = _conn(DB_COUNCIL)
    cur = c.execute(
        "INSERT INTO runs(ts, model_expert, model_synth, context_json) VALUES(?,?,?,?)",
        (now_iso(), model_expert, model_synth, json.dumps(bundle)),
    )
    run_id = cur.lastrowid
    for eo in expert_out:
        c.execute("INSERT INTO expert_outputs(run_id, expert, findings_json) VALUES(?,?,?)", (run_id, eo["expert"], json.dumps(eo)))
    for r in ranked:
        c.execute(
            "INSERT INTO recommendations(run_id, rank, title, rationale, confidence, created_at) VALUES(?,?,?,?,?,?)",
            (run_id, r["rank"], r["title"], r["rationale"], r["confidence"], now_iso()),
        )
    c.commit()
    return {"ok": True, "run_id": run_id, "recommendations": ranked}


def digest(run_id: int | None = None) -> dict:
    c = _conn(DB_COUNCIL)
    if run_id is None:
        row = c.execute("SELECT id FROM runs ORDER BY id DESC LIMIT 1").fetchone()
        if not row:
            return {"ok": False, "error": "No runs found"}
        run_id = row[0]
    rows = c.execute(
        "SELECT rank, title, rationale, confidence, status FROM recommendations WHERE run_id=? ORDER BY rank ASC",
        (run_id,),
    ).fetchall()
    lines = [f"Nightly BI Council Digest (run #{run_id})"]
    for r in rows:
        lines.append(f"{r[0]}. {r[1]} [conf={r[3]:.2f}, status={r[4]}]\n   {r[2]}")
    return {"ok": True, "run_id": run_id, "digest": "\n".join(lines)}


def list_recs(status: str, limit: int) -> list[dict]:
    c = _conn(DB_COUNCIL)
    where = ""
    params: list[Any] = []
    if status:
        where = "WHERE status=?"
        params.append(status)
    params.append(limit)
    rows = c.execute(
        f"SELECT id, run_id, rank, title, confidence, status, created_at FROM recommendations {where} ORDER BY id DESC LIMIT ?",
        params,
    ).fetchall()
    return [
        {
            "id": r[0],
            "run_id": r[1],
            "rank": r[2],
            "title": r[3],
            "confidence": r[4],
            "status": r[5],
            "created_at": r[6],
        }
        for r in rows
    ]


def feedback(rec_id: int, decision: str, note: str) -> dict:
    if decision not in {"accepted", "rejected", "produced"}:
        raise ValueError("decision must be accepted|rejected|produced")
    c = _conn(DB_COUNCIL)
    c.execute("UPDATE recommendations SET status=?, feedback_note=? WHERE id=?", (decision, note, rec_id))
    c.commit()
    return {"ok": True, "rec_id": rec_id, "status": decision}


def main() -> int:
    ap = argparse.ArgumentParser(description="Business Intelligence Council")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init")

    for name in ["sync-chat", "sync-pm", "sync-crm", "sync-social", "sync-financial"]:
        sp = sub.add_parser(name)
        sp.add_argument("--input-json", required=True)

    run = sub.add_parser("run")
    run.add_argument("--expert-model", default=os.getenv("BI_EXPERT_MODEL", "opus"))
    run.add_argument("--synth-model", default=os.getenv("BI_SYNTH_MODEL", "sonnet"))

    dg = sub.add_parser("digest")
    dg.add_argument("--run-id", type=int, default=0)

    ls = sub.add_parser("list-recs")
    ls.add_argument("--status", default="")
    ls.add_argument("--limit", type=int, default=20)

    fb = sub.add_parser("feedback")
    fb.add_argument("--rec-id", type=int, required=True)
    fb.add_argument("--decision", required=True)
    fb.add_argument("--note", default="")

    args = ap.parse_args()
    init_dbs()

    if args.cmd == "init":
        print(json.dumps({"ok": True, "base": str(BASE)}, indent=2))
    elif args.cmd == "sync-chat":
        print(json.dumps(sync_chat(args.input_json), indent=2))
    elif args.cmd == "sync-pm":
        print(json.dumps(sync_pm(args.input_json), indent=2))
    elif args.cmd == "sync-crm":
        print(json.dumps(sync_crm(args.input_json), indent=2))
    elif args.cmd == "sync-social":
        print(json.dumps(sync_social(args.input_json), indent=2))
    elif args.cmd == "sync-financial":
        print(json.dumps(sync_financial(args.input_json), indent=2))
    elif args.cmd == "run":
        print(json.dumps(run_council(args.expert_model, args.synth_model), indent=2))
    elif args.cmd == "digest":
        print(json.dumps(digest(args.run_id or None), indent=2))
    elif args.cmd == "list-recs":
        print(json.dumps(list_recs(args.status, args.limit), indent=2))
    elif args.cmd == "feedback":
        print(json.dumps(feedback(args.rec_id, args.decision, args.note), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
