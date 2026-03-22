#!/usr/bin/env python3
"""OpenClaw session transcript indexer + search (local, zero-deps).

Indexes ~/.openclaw/agents/*/sessions/*.jsonl into a SQLite FTS5 database.

Why: fast grep-like recall across prior sessions without embedding costs.

Usage:
  # Build/update index (incremental by session file mtime)
  ./transcript_index.py build --db ~/.openclaw/transcripts_fts.sqlite

  # Search
  ./transcript_index.py search "schwab token" --db ~/.openclaw/transcripts_fts.sqlite --limit 15

Notes:
- Requires SQLite built with FTS5 (macOS system sqlite3 typically has it).
- We only index text blocks from message entries (role=user|assistant|tool).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import sqlite3
import sys
from typing import Iterable, Optional

DEFAULT_SESSIONS_GLOB = "~/.openclaw/agents/*/sessions/*.jsonl"


def utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def connect(db_path: str) -> sqlite3.Connection:
    p = pathlib.Path(os.path.expanduser(db_path))
    p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(p))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    return conn


def ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS indexed_sessions (
          session_id TEXT PRIMARY KEY,
          file_path TEXT NOT NULL,
          file_mtime REAL NOT NULL,
          indexed_at TEXT NOT NULL
        );

        -- FTS content. We keep metadata columns directly in the FTS table
        -- for simplicity; size is fine for local use.
        CREATE VIRTUAL TABLE IF NOT EXISTS transcript_fts USING fts5(
          content,
          session_id UNINDEXED,
          msg_id UNINDEXED,
          role UNINDEXED,
          ts UNINDEXED,
          tokenize='porter'
        );

        CREATE INDEX IF NOT EXISTS idx_transcript_session ON indexed_sessions(session_id);
        """
    )


def iter_session_files(glob_pat: str) -> Iterable[pathlib.Path]:
    pat = os.path.expanduser(glob_pat)
    for p in sorted(pathlib.Path("/").glob(pat.lstrip("/"))):
        # pathlib.Path('/').glob expects relative; we just reconstruct.
        # If pattern is absolute already, handle that too.
        yield p


def extract_text_from_message_content(content) -> str:
    # OpenClaw message.content is typically a list of blocks: {type:'text', text:'...'}
    if not content:
        return ""

    parts: list[str] = []
    if isinstance(content, list):
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                t = block.get("text")
                if t:
                    parts.append(str(t))
            elif isinstance(block, str):
                parts.append(block)
    elif isinstance(content, str):
        parts.append(content)
    return "\n".join(parts).strip()


def parse_jsonl_messages(file_path: pathlib.Path) -> Iterable[dict]:
    with file_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue

            if obj.get("type") != "message":
                continue

            msg = obj.get("message") or {}
            role = msg.get("role")
            if role not in ("user", "assistant", "tool", "system"):
                # Keep unknown roles but mark them.
                role = role or "unknown"

            content = extract_text_from_message_content(msg.get("content"))
            if not content:
                continue

            yield {
                "session_id": _session_id_from_path(file_path),
                "msg_id": obj.get("id") or msg.get("id") or "",
                "role": role,
                "ts": obj.get("timestamp") or msg.get("timestamp") or "",
                "content": content,
            }


def _session_id_from_path(p: pathlib.Path) -> str:
    # filename is typically <uuid>.jsonl
    return p.stem


def reindex_session(conn: sqlite3.Connection, file_path: pathlib.Path) -> int:
    session_id = _session_id_from_path(file_path)

    # Delete previous rows for session_id.
    conn.execute("DELETE FROM transcript_fts WHERE session_id = ?", (session_id,))

    n = 0
    for m in parse_jsonl_messages(file_path):
        conn.execute(
            "INSERT INTO transcript_fts(content, session_id, msg_id, role, ts) VALUES (?,?,?,?,?)",
            (m["content"], m["session_id"], m["msg_id"], m["role"], str(m["ts"])),
        )
        n += 1

    mtime = file_path.stat().st_mtime
    conn.execute(
        "INSERT INTO indexed_sessions(session_id, file_path, file_mtime, indexed_at) "
        "VALUES (?,?,?,?) "
        "ON CONFLICT(session_id) DO UPDATE SET file_path=excluded.file_path, file_mtime=excluded.file_mtime, indexed_at=excluded.indexed_at",
        (session_id, str(file_path), float(mtime), utc_now_iso()),
    )

    return n


def build(conn: sqlite3.Connection, glob_pat: str, force: bool = False) -> dict:
    ensure_schema(conn)
    stats = {"scanned": 0, "reindexed": 0, "messages": 0, "skipped": 0}

    # Build current mtimes.
    for file_path in iter_session_files(glob_pat):
        if not file_path.exists() or not file_path.is_file():
            continue

        stats["scanned"] += 1
        session_id = _session_id_from_path(file_path)
        mtime = file_path.stat().st_mtime

        row = conn.execute(
            "SELECT file_mtime FROM indexed_sessions WHERE session_id = ?",
            (session_id,),
        ).fetchone()

        needs = force or (row is None) or (float(row["file_mtime"]) < float(mtime))
        if not needs:
            stats["skipped"] += 1
            continue

        n = reindex_session(conn, file_path)
        stats["reindexed"] += 1
        stats["messages"] += n

    conn.commit()
    return stats


def search(conn: sqlite3.Connection, q: str, limit: int = 10) -> list[dict]:
    ensure_schema(conn)
    cur = conn.execute(
        """
        SELECT
          session_id,
          msg_id,
          role,
          ts,
          snippet(transcript_fts, 0, '[', ']', ' … ', 12) AS snippet,
          bm25(transcript_fts) AS score
        FROM transcript_fts
        WHERE transcript_fts MATCH ?
        ORDER BY score
        LIMIT ?;
        """,
        (q, int(limit)),
    )
    return [dict(r) for r in cur.fetchall()]


def cmd_build(args: argparse.Namespace) -> int:
    conn = connect(args.db)
    stats = build(conn, args.glob, force=args.force)
    print(json.dumps(stats, indent=2))
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    conn = connect(args.db)
    rows = search(conn, args.query, limit=args.limit)
    for r in rows:
        print(f"{r['score']:.3f} | {r['role']} | {r['session_id']} | {r['ts']}\n  {r['snippet']}\n")
    return 0


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    ap_b = sub.add_parser("build", help="Build or incrementally update the FTS index")
    ap_b.add_argument("--db", required=True, help="Path to SQLite db")
    ap_b.add_argument("--glob", default=DEFAULT_SESSIONS_GLOB, help="Glob of session jsonl files")
    ap_b.add_argument("--force", action="store_true", help="Force reindex all sessions")
    ap_b.set_defaults(fn=cmd_build)

    ap_s = sub.add_parser("search", help="Search the index")
    ap_s.add_argument("query")
    ap_s.add_argument("--db", required=True, help="Path to SQLite db")
    ap_s.add_argument("--limit", type=int, default=10)
    ap_s.set_defaults(fn=cmd_search)

    args = ap.parse_args(argv)
    return int(args.fn(args))


if __name__ == "__main__":
    raise SystemExit(main())
