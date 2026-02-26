#!/usr/bin/env python3
"""checkpoint_store.py

Surgical durable-execution helper for cron/agent loops.

Goal: allow step-level checkpointing so a loop can resume after crash/restart
without repeating irreversible work.

Storage: self_improvement/tasks.db (SQLite). We deliberately do NOT use Postgres
here to keep reliability high and reduce env coupling.

Table: loop_checkpoints
  (loop_name, run_id, step_name) is the natural primary key.

Usage pattern in a loop:
  run_id = os.getenv('OPENCLAW_RUN_ID') or datetime.utcnow().isoformat()
  store = CheckpointStore(loop_name='macklemore_discovery', run_id=run_id)

  if not store.is_done('review_tasks'):
      ...
      store.mark_done('review_tasks', meta={'count': 12})

  if not store.is_done('apply_patch'):
      ...
      store.mark_done('apply_patch', idempotency_key='git:sha:...')

CLI:
  checkpoint_store.py init
  checkpoint_store.py status --loop LOOP --run RUN
  checkpoint_store.py done   --loop LOOP --run RUN --step STEP [--meta JSON] [--key KEY]
  checkpoint_store.py reset  --loop LOOP --run RUN [--step STEP]
"""

import argparse
import json
import os
import sqlite3
import time
from dataclasses import dataclass
from typing import Any, Optional

WORKSPACE = "/Users/mfethe/openclaw-shared/workspace"
DB_PATH = os.path.join(WORKSPACE, "self_improvement", "tasks.db")


DDL = """
CREATE TABLE IF NOT EXISTS loop_checkpoints (
  loop_name TEXT NOT NULL,
  run_id TEXT NOT NULL,
  step_name TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'done',
  idempotency_key TEXT,
  meta_json TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (loop_name, run_id, step_name)
);
"""


def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = _conn()
    cur = conn.cursor()
    cur.execute(DDL)
    conn.commit()
    conn.close()


@dataclass
class CheckpointStore:
    loop_name: str
    run_id: str

    def is_done(self, step_name: str) -> bool:
        init_db()
        conn = _conn()
        cur = conn.cursor()
        cur.execute(
            """SELECT status FROM loop_checkpoints WHERE loop_name=? AND run_id=? AND step_name=?""",
            (self.loop_name, self.run_id, step_name),
        )
        row = cur.fetchone()
        conn.close()
        return bool(row and row["status"] == "done")

    def mark_done(
        self,
        step_name: str,
        meta: Optional[dict[str, Any]] = None,
        idempotency_key: Optional[str] = None,
    ) -> None:
        init_db()
        conn = _conn()
        cur = conn.cursor()
        meta_json = json.dumps(meta) if meta is not None else None
        cur.execute(
            """
            INSERT INTO loop_checkpoints (loop_name, run_id, step_name, status, idempotency_key, meta_json, updated_at)
            VALUES (?, ?, ?, 'done', ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(loop_name, run_id, step_name)
            DO UPDATE SET status='done', idempotency_key=excluded.idempotency_key, meta_json=excluded.meta_json, updated_at=CURRENT_TIMESTAMP
            """,
            (self.loop_name, self.run_id, step_name, idempotency_key, meta_json),
        )
        conn.commit()
        conn.close()

    def reset(self, step_name: Optional[str] = None) -> int:
        init_db()
        conn = _conn()
        cur = conn.cursor()
        if step_name:
            cur.execute(
                "DELETE FROM loop_checkpoints WHERE loop_name=? AND run_id=? AND step_name=?",
                (self.loop_name, self.run_id, step_name),
            )
        else:
            cur.execute(
                "DELETE FROM loop_checkpoints WHERE loop_name=? AND run_id=?",
                (self.loop_name, self.run_id),
            )
        n = cur.rowcount
        conn.commit()
        conn.close()
        return n

    def status(self) -> list[dict[str, Any]]:
        init_db()
        conn = _conn()
        cur = conn.cursor()
        cur.execute(
            """SELECT step_name, status, idempotency_key, meta_json, created_at, updated_at
               FROM loop_checkpoints WHERE loop_name=? AND run_id=? ORDER BY updated_at ASC""",
            (self.loop_name, self.run_id),
        )
        rows = cur.fetchall()
        conn.close()
        out = []
        for r in rows:
            out.append(
                {
                    "step": r["step_name"],
                    "status": r["status"],
                    "idempotency_key": r["idempotency_key"],
                    "meta": json.loads(r["meta_json"]) if r["meta_json"] else None,
                    "created_at": r["created_at"],
                    "updated_at": r["updated_at"],
                }
            )
        return out


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init")

    ps = sub.add_parser("status")
    ps.add_argument("--loop", required=True)
    ps.add_argument("--run", required=True)

    pd = sub.add_parser("done")
    pd.add_argument("--loop", required=True)
    pd.add_argument("--run", required=True)
    pd.add_argument("--step", required=True)
    pd.add_argument("--key")
    pd.add_argument("--meta", help="JSON object")

    pr = sub.add_parser("reset")
    pr.add_argument("--loop", required=True)
    pr.add_argument("--run", required=True)
    pr.add_argument("--step")

    args = p.parse_args()

    if args.cmd == "init":
        init_db()
        print(f"ok: initialized loop_checkpoints in {DB_PATH}")
        return

    store = CheckpointStore(loop_name=args.loop, run_id=args.run)

    if args.cmd == "status":
        print(json.dumps(store.status(), indent=2))
        return

    if args.cmd == "done":
        meta = json.loads(args.meta) if args.meta else None
        store.mark_done(args.step, meta=meta, idempotency_key=args.key)
        print("ok")
        return

    if args.cmd == "reset":
        n = store.reset(args.step)
        print(f"ok: deleted {n}")
        return


if __name__ == "__main__":
    main()
