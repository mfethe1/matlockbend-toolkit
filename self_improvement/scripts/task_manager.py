#!/usr/bin/env python3
import argparse
import json
import sys
import os
from datetime import datetime

# Configuration
DB_HOST = os.getenv("PGHOST", "localhost")
DB_NAME = os.getenv("PGDATABASE", "memu")
DB_USER = os.getenv("PGUSER", "mfethe")
DB_PASS = os.getenv("PGPASSWORD", "")
SQLITE_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tasks.db")
# Allow forcing DB type via env var, default to auto-detect based on availability
FORCE_DB_TYPE = os.getenv("MEMU_DB_TYPE")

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
                cursor_factory=psycopg2.extras.RealDictCursor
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
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                priority TEXT DEFAULT 'medium',
                queen_owner TEXT DEFAULT 'all',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS trajectories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER,
                steps_json TEXT,
                success_score REAL,
                model_used TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(task_id) REFERENCES tasks(id)
            )
        """)
        conn.commit()
        conn.close()

def add_task(title, priority, owner):
    init_db()
    conn = get_db()
    cursor = conn.cursor()
    if DB_TYPE == "postgres":
        cursor.execute(
            "INSERT INTO tasks (title, status, priority, queen_owner) VALUES (%s, 'pending', %s, %s) RETURNING id",
            (title, priority, owner)
        )
        task_id = cursor.fetchone()[0]
    else:
        cursor.execute(
            "INSERT INTO tasks (title, status, priority, queen_owner) VALUES (?, 'pending', ?, ?)",
            (title, priority, owner)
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
            (task_id, json.dumps(steps), success_score, model)
        )
    else:
        cursor.execute(
            "INSERT INTO trajectories (task_id, steps_json, success_score, model_used) VALUES (?, ?, ?, ?)",
            (task_id, json.dumps(steps), success_score, model)
        )
    conn.commit()
    print("Trajectory logged.")
    conn.close()

def list_tasks(status='pending', format='text'):
    init_db()
    conn = get_db()
    cursor = conn.cursor()
    # Use appropriate placeholder
    ph = "%s" if DB_TYPE == "postgres" else "?"
    
    cursor.execute(f"SELECT * FROM tasks WHERE status = {ph} ORDER BY priority DESC, created_at ASC", (status,))
    rows = cursor.fetchall()
    
    if format == 'markdown':
        print("| ID | Title | Priority | Owner | Status |")
        print("|---|---|---|---|---|")
        for row in rows:
            print(f"| {row['id']} | {row['title']} | {row['priority']} | {row['queen_owner']} | {row['status']} |")
    else:
        if not rows:
            print("No tasks found.")
        for row in rows:
            # Access by name works for both dict cursor (pg) and Row (sqlite)
            print(f"[{row['id']}] {row['title']} (Pri: {row['priority']} | Owner: {row['queen_owner']})")
    conn.close()

def complete_task(task_id):
    init_db()
    conn = get_db()
    cursor = conn.cursor()
    ph = "%s" if DB_TYPE == "postgres" else "?"
    cursor.execute(f"UPDATE tasks SET status = 'completed', updated_at = CURRENT_TIMESTAMP WHERE id = {ph}", (task_id,))
    conn.commit()
    print(f"Task {task_id} marked as completed.")
    conn.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Living Intelligence Task Manager")
    subparsers = parser.add_subparsers(dest="command")

    add_p = subparsers.add_parser("add")
    add_p.add_argument("title")
    add_p.add_argument("--priority", default="medium")
    add_p.add_argument("--owner", default="all")

    traj_p = subparsers.add_parser("trajectory")
    traj_p.add_argument("task_id", type=int)
    traj_p.add_argument("steps_json")
    traj_p.add_argument("score", type=float)
    traj_p.add_argument("model")

    list_p = subparsers.add_parser("list")
    list_p.add_argument("--format", choices=["text", "markdown"], default="text")
    
    comp_p = subparsers.add_parser("complete")
    comp_p.add_argument("task_id", type=int)

    args = parser.parse_args()

    if args.command == "add":
        add_task(args.title, args.priority, args.owner)
    elif args.command == "trajectory":
        log_trajectory(args.task_id, json.loads(args.steps_json), args.score, args.model)
    elif args.command == "list":
        list_tasks(format=args.format)
    elif args.command == "complete":
        complete_task(args.task_id)
    else:
        parser.print_help()
