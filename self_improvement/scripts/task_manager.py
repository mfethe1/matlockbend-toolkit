#!/usr/bin/env python3
import argparse
import json
import sys
import os

# Configuration
DB_HOST = os.getenv("PGHOST", "localhost")
DB_NAME = os.getenv("PGDATABASE", "memu")
DB_USER = os.getenv("PGUSER", "mfethe")
DB_PASS = os.getenv("PGPASSWORD", "")
SQLITE_DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tasks.db"
)
# Allow forcing DB type via env var, default to auto-detect based on availability
FORCE_DB_TYPE = os.getenv("MEMU_DB_TYPE")

PRIORITY_ORDER = ["critical", "high", "medium", "low"]
DONE_STATUSES = {"done", "completed"}

# Attempt to import psycopg2, fallback to sqlite3 if missing or forced
try:
    if FORCE_DB_TYPE == "sqlite":
        raise ImportError("Forced sqlite")
    import psycopg2
    import psycopg2.extras

    DB_TYPE = "postgres"
except ImportError:
    import sqlite3

    DB_TYPE = "sqlite"


def get_db():
    if DB_TYPE == "postgres":
        try:
            conn = psycopg2.connect(
                host=DB_HOST,
                database=DB_NAME,
                user=DB_USER,
                password=DB_PASS,
                cursor_factory=psycopg2.extras.RealDictCursor,
            )
            return conn
        except Exception as e:
            print(f"Postgres connection failed: {e}")
            sys.exit(1)
    else:
        try:
            conn = sqlite3.connect(SQLITE_DB_PATH)
            conn.row_factory = sqlite3.Row
            return conn
        except Exception as e:
            print(f"SQLite connection failed: {e}")
            sys.exit(1)


def init_db():
    if DB_TYPE == "sqlite":
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                priority TEXT DEFAULT 'medium',
                queen_owner TEXT DEFAULT 'all',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS trajectories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER,
                steps_json TEXT,
                success_score REAL,
                model_used TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(task_id) REFERENCES tasks(id)
            )
        """
        )

        # Step-level durable execution checkpoints for cron/agent loops (sqlite-only).
        cursor.execute(
            """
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
            )
        """
        )

        # Indexes for common queries
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_tasks_status_priority_created ON tasks(status, priority, created_at)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_trajectories_task_id_created ON trajectories(task_id, created_at)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_loop_checkpoints_lookup ON loop_checkpoints(loop_name, run_id, status)"
        )

        # Keep tasks.updated_at correct even when updated outside our helper.
        # NOTE: SQLite can't mutate NEW.* directly; use an AFTER UPDATE trigger.
        cursor.execute(
            """
            CREATE TRIGGER IF NOT EXISTS trg_tasks_touch_updated_at
            AFTER UPDATE ON tasks
            FOR EACH ROW
            WHEN NEW.updated_at = OLD.updated_at
            BEGIN
              UPDATE tasks SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
            END;
            """
        )

        conn.commit()
        conn.close()


def add_task(title, priority, owner):
    init_db()
    conn = get_db()
    cursor = conn.cursor()

    if DB_TYPE == "postgres":
        cursor.execute(
            "INSERT INTO tasks (title, status, priority, queen_owner) VALUES (%s, 'pending', %s, %s) RETURNING id",
            (title, priority, owner),
        )
        task_id = cursor.fetchone()[0]
    else:
        cursor.execute(
            "INSERT INTO tasks (title, status, priority, queen_owner) VALUES (?, 'pending', ?, ?)",
            (title, priority, owner),
        )
        task_id = cursor.lastrowid

    conn.commit()
    print(f"Task added with ID: {task_id}")
    conn.close()


def log_trajectory(task_id, steps, success_score, model):
    init_db()
    conn = get_db()
    cursor = conn.cursor()

    if DB_TYPE == "postgres":
        cursor.execute(
            "INSERT INTO trajectories (task_id, steps_json, success_score, model_used) VALUES (%s, %s, %s, %s)",
            (task_id, json.dumps(steps), success_score, model),
        )
    else:
        cursor.execute(
            "INSERT INTO trajectories (task_id, steps_json, success_score, model_used) VALUES (?, ?, ?, ?)",
            (task_id, json.dumps(steps), success_score, model),
        )

    conn.commit()
    print("Trajectory logged.")
    conn.close()


def _priority_order_sql():
    """Return SQL CASE expression that sorts priorities as critical>high>medium>low."""
    cases = " ".join(
        [f"WHEN '{p}' THEN {i}" for i, p in enumerate(PRIORITY_ORDER, start=1)]
    )
    return f"CASE priority {cases} ELSE 999 END"


def list_tasks(status="pending", format="text"):
    """List tasks.

    status:
      - pending (default)
      - done (includes done + completed)
      - all
      - or any exact status value stored in DB
    """
    init_db()
    conn = get_db()
    cursor = conn.cursor()

    order_expr = _priority_order_sql()

    if status == "all":
        query = f"SELECT * FROM tasks ORDER BY {order_expr} ASC, created_at ASC"
        cursor.execute(query)
    elif status == "done":
        if DB_TYPE == "postgres":
            query = (
                f"SELECT * FROM tasks WHERE status = ANY(%s) ORDER BY {order_expr} ASC, created_at ASC"
            )
            cursor.execute(query, (list(DONE_STATUSES),))
        else:
            placeholders = ",".join(["?"] * len(DONE_STATUSES))
            query = (
                f"SELECT * FROM tasks WHERE status IN ({placeholders}) ORDER BY {order_expr} ASC, created_at ASC"
            )
            cursor.execute(query, tuple(DONE_STATUSES))
    else:
        ph = "%s" if DB_TYPE == "postgres" else "?"
        query = (
            f"SELECT * FROM tasks WHERE status = {ph} ORDER BY {order_expr} ASC, created_at ASC"
        )
        cursor.execute(query, (status,))

    rows = cursor.fetchall()

    if format == "markdown":
        print("| ID | Title | Priority | Owner | Status |")
        print("|---|---|---|---|---|")
        for row in rows:
            print(
                f"| {row['id']} | {row['title']} | {row['priority']} | {row['queen_owner']} | {row['status']} |"
            )
    else:
        if not rows:
            print("No tasks found.")
        for row in rows:
            print(
                f"[{row['id']}] {row['title']} (Pri: {row['priority']} | Owner: {row['queen_owner']} | Status: {row['status']})"
            )

    conn.close()


def complete_task(task_id, to_status="done"):
    init_db()
    conn = get_db()
    cursor = conn.cursor()
    ph = "%s" if DB_TYPE == "postgres" else "?"

    cursor.execute(
        f"UPDATE tasks SET status = {ph}, updated_at = CURRENT_TIMESTAMP WHERE id = {ph}",
        (to_status, task_id),
    )
    conn.commit()
    print(f"Task {task_id} marked as {to_status}.")
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Living Intelligence Task Manager")
    subparsers = parser.add_subparsers(dest="command")

    add_p = subparsers.add_parser("add")
    add_p.add_argument("title")
    add_p.add_argument("--priority", default="medium", choices=PRIORITY_ORDER)
    add_p.add_argument("--owner", default="all")

    traj_p = subparsers.add_parser("trajectory")
    traj_p.add_argument("task_id", type=int)
    traj_p.add_argument("steps_json")
    traj_p.add_argument("score", type=float)
    traj_p.add_argument("model")

    list_p = subparsers.add_parser("list")
    list_p.add_argument("--format", choices=["text", "markdown"], default="text")
    list_p.add_argument(
        "--status",
        default="pending",
        help="pending (default), done, all, or an exact status string",
    )

    comp_p = subparsers.add_parser("complete")
    comp_p.add_argument("task_id", type=int)
    comp_p.add_argument(
        "--to-status",
        default="done",
        help="Status to set (default: done). Useful for legacy 'completed'.",
    )

    args = parser.parse_args()

    if args.command == "add":
        add_task(args.title, args.priority, args.owner)
    elif args.command == "trajectory":
        log_trajectory(args.task_id, json.loads(args.steps_json), args.score, args.model)
    elif args.command == "list":
        list_tasks(status=args.status, format=args.format)
    elif args.command == "complete":
        complete_task(args.task_id, to_status=args.to_status)
    else:
        parser.print_help()
