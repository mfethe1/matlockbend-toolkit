#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sqlite3
from pathlib import Path
from typing import Any

ROOT = Path("/Users/mfethe/openclaw-shared/workspace")
LOG_DIR = ROOT / "data" / "logs"
DB = ROOT / "artifacts" / "logging_infra" / "logs.db"
ARCHIVE_DIR = ROOT / "artifacts" / "logging_infra" / "archives"

SECRET_PATTERNS = [
    r"sk-[A-Za-z0-9]{20,}",
    r"AKIA[0-9A-Z]{16}",
    r"Bearer\s+[A-Za-z0-9\-._~+/]+=*",
    r"(?i)(password|api[_-]?key|token)\s*[:=]\s*\S+",
]


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _redact_text(text: str) -> str:
    out = text
    for p in SECRET_PATTERNS:
        out = re.sub(p, "[REDACTED_SECRET]", out)
    return out


def _redact_obj(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _redact_obj(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_redact_obj(x) for x in obj]
    if isinstance(obj, str):
        return _redact_text(obj)
    return obj


def _ensure() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    DB.parent.mkdir(parents=True, exist_ok=True)
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)


def log_event(event: str, level: str, message: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    _ensure()
    rec = {
        "timestamp": now_iso(),
        "event": event,
        "level": level,
        "message": message,
        "payload": payload or {},
    }
    rec = _redact_obj(rec)
    line = json.dumps(rec, separators=(",", ":"))
    with (LOG_DIR / f"{event}.jsonl").open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    with (LOG_DIR / "all.jsonl").open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    return rec


def _iter_logs() -> list[dict[str, Any]]:
    if not LOG_DIR.exists():
        return []
    out = []
    for fp in LOG_DIR.glob("*.jsonl"):
        for ln in fp.read_text(encoding="utf-8", errors="ignore").splitlines():
            try:
                o = json.loads(ln)
                o["_file"] = fp.name
                out.append(o)
            except Exception:
                continue
    return out


def view(event: str, level: str, contains: str, start: str, end: str, limit: int) -> list[dict[str, Any]]:
    rows = _iter_logs()
    start_dt = dt.datetime.fromisoformat(start) if start else None
    end_dt = dt.datetime.fromisoformat(end) if end else None
    out = []
    for r in rows:
        if event and r.get("event") != event:
            continue
        if level and str(r.get("level", "")).lower() != level.lower():
            continue
        blob = json.dumps(r).lower()
        if contains and contains.lower() not in blob:
            continue
        try:
            ts = dt.datetime.fromisoformat(str(r.get("timestamp")).replace("Z", "+00:00"))
        except Exception:
            continue
        if start_dt and ts < start_dt:
            continue
        if end_dt and ts > end_dt:
            continue
        out.append(r)
    out.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    return out[:limit]


def _conn(path: Path) -> sqlite3.Connection:
    c = sqlite3.connect(path)
    c.execute("PRAGMA journal_mode=WAL")
    c.executescript(
        """
        CREATE TABLE IF NOT EXISTS structured_logs(
          id INTEGER PRIMARY KEY,
          hash TEXT UNIQUE,
          timestamp TEXT,
          event TEXT,
          level TEXT,
          message TEXT,
          payload_json TEXT,
          source_file TEXT,
          ingested_at TEXT
        );
        CREATE TABLE IF NOT EXISTS raw_server_logs(
          id INTEGER PRIMARY KEY,
          hash TEXT UNIQUE,
          timestamp TEXT,
          source_file TEXT,
          line TEXT,
          ingested_at TEXT
        );
        """
    )
    return c


def _h(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8", errors="ignore")).hexdigest()


def ingest(raw_log_dir: str = str(Path.home() / ".openclaw" / "logs")) -> dict[str, Any]:
    _ensure()
    c = _conn(DB)
    ins_struct = 0
    ins_raw = 0

    for fp in LOG_DIR.glob("*.jsonl"):
        for ln in fp.read_text(encoding="utf-8", errors="ignore").splitlines():
            try:
                o = json.loads(ln)
            except Exception:
                continue
            key = _h(f"{fp.name}:{ln}")
            try:
                c.execute(
                    "INSERT INTO structured_logs(hash,timestamp,event,level,message,payload_json,source_file,ingested_at) VALUES(?,?,?,?,?,?,?,?)",
                    (
                        key,
                        o.get("timestamp"),
                        o.get("event"),
                        o.get("level"),
                        o.get("message"),
                        json.dumps(o.get("payload", {})),
                        fp.name,
                        now_iso(),
                    ),
                )
                ins_struct += 1
            except sqlite3.IntegrityError:
                pass

    rdir = Path(raw_log_dir)
    if rdir.exists():
        for fp in rdir.glob("*.log"):
            for ln in fp.read_text(encoding="utf-8", errors="ignore").splitlines():
                key = _h(f"{fp.name}:{ln}")
                ts_guess = now_iso()
                m = re.search(r"(\d{4}-\d{2}-\d{2}[^\s]*)", ln)
                if m:
                    ts_guess = m.group(1)
                try:
                    c.execute(
                        "INSERT INTO raw_server_logs(hash,timestamp,source_file,line,ingested_at) VALUES(?,?,?,?,?)",
                        (key, ts_guess, fp.name, ln, now_iso()),
                    )
                    ins_raw += 1
                except sqlite3.IntegrityError:
                    pass

    c.commit()
    return {"ok": True, "structured_inserted": ins_struct, "raw_inserted": ins_raw, "db": str(DB)}


def rotate(max_mb: int = 50, keep: int = 3) -> dict[str, Any]:
    _ensure()
    rotated = []
    threshold = max_mb * 1024 * 1024
    for fp in LOG_DIR.glob("*.jsonl"):
        if fp.stat().st_size <= threshold:
            continue
        # shift older rotations
        for i in range(keep, 0, -1):
            src = fp.with_suffix(fp.suffix + f".{i}")
            dst = fp.with_suffix(fp.suffix + f".{i+1}")
            if src.exists():
                if i == keep:
                    src.unlink(missing_ok=True)
                else:
                    src.replace(dst)
        fp.replace(fp.with_suffix(fp.suffix + ".1"))
        fp.touch()
        rotated.append(fp.name)
    return {"ok": True, "rotated": rotated, "keep": keep, "threshold_mb": max_mb}


def archive_old(months_back: int = 1) -> dict[str, Any]:
    _ensure()
    c = _conn(DB)
    cutoff = (dt.datetime.now(dt.timezone.utc).replace(day=1) - dt.timedelta(days=30 * months_back)).isoformat()

    rows = c.execute(
        "SELECT hash,timestamp,event,level,message,payload_json,source_file,ingested_at FROM structured_logs WHERE timestamp < ? AND event IN ('interaction','api_call')",
        (cutoff,),
    ).fetchall()
    if not rows:
        return {"ok": True, "archived": 0, "cutoff": cutoff}

    month = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m")
    adb = ARCHIVE_DIR / f"logs-{month}.db"
    ac = _conn(adb)
    archived = 0
    for r in rows:
        try:
            ac.execute(
                "INSERT INTO structured_logs(hash,timestamp,event,level,message,payload_json,source_file,ingested_at) VALUES(?,?,?,?,?,?,?,?)",
                r,
            )
            c.execute("DELETE FROM structured_logs WHERE hash=?", (r[0],))
            archived += 1
        except sqlite3.IntegrityError:
            c.execute("DELETE FROM structured_logs WHERE hash=?", (r[0],))
    ac.commit()
    c.commit()
    return {"ok": True, "archived": archived, "archive_db": str(adb), "cutoff": cutoff}


def main() -> int:
    ap = argparse.ArgumentParser(description="Structured logging infrastructure")
    sub = ap.add_subparsers(dest="cmd", required=True)

    lg = sub.add_parser("log")
    lg.add_argument("--event", required=True)
    lg.add_argument("--level", default="info")
    lg.add_argument("--message", required=True)
    lg.add_argument("--payload", default="{}")

    vw = sub.add_parser("view")
    vw.add_argument("--event", default="")
    vw.add_argument("--level", default="")
    vw.add_argument("--contains", default="")
    vw.add_argument("--start", default="")
    vw.add_argument("--end", default="")
    vw.add_argument("--limit", type=int, default=200)
    vw.add_argument("--json", action="store_true")

    ig = sub.add_parser("ingest")
    ig.add_argument("--raw-log-dir", default=str(Path.home() / ".openclaw" / "logs"))

    rt = sub.add_parser("rotate")
    rt.add_argument("--max-mb", type=int, default=50)
    rt.add_argument("--keep", type=int, default=3)

    ar = sub.add_parser("archive")
    ar.add_argument("--months-back", type=int, default=1)

    args = ap.parse_args()

    if args.cmd == "log":
        out = log_event(args.event, args.level, args.message, json.loads(args.payload))
    elif args.cmd == "view":
        out = view(args.event, args.level, args.contains, args.start, args.end, args.limit)
    elif args.cmd == "ingest":
        out = ingest(args.raw_log_dir)
    elif args.cmd == "rotate":
        out = rotate(args.max_mb, args.keep)
    elif args.cmd == "archive":
        out = archive_old(args.months_back)
    else:
        out = {"ok": False}

    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
