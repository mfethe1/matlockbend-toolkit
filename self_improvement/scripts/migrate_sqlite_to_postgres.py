#!/usr/bin/env python3
import sqlite3
import psycopg2
import json
import os

SQLITE_DB = "self_improvement/tasks.db"
PG_HOST = os.getenv("PGHOST", "localhost")
PG_DB = os.getenv("PGDATABASE", "memu")
PG_USER = os.getenv("PGUSER", "mfethe")
PG_PASS = os.getenv("PGPASSWORD", "")

def migrate():
    print(f"Migrating {SQLITE_DB} to Postgres ({PG_DB})...")
    
    # SQLite connection
    conn_sqlite = sqlite3.connect(SQLITE_DB)
    conn_sqlite.row_factory = sqlite3.Row
    cur_sqlite = conn_sqlite.cursor()

    # Postgres connection
    try:
        conn_pg = psycopg2.connect(
            host=PG_HOST,
            database=PG_DB,
            user=PG_USER,
            password=PG_PASS
        )
        cur_pg = conn_pg.cursor()
    except Exception as e:
        print(f"Postgres connection failed: {e}")
        return

    # Clear Postgres tables first (optional but safer for dev)
    cur_pg.execute("TRUNCATE trajectories, tasks CASCADE;")
    print("Truncated Postgres tables.")

    # Migrate Tasks
    print("Migrating tasks...")
    cur_sqlite.execute("SELECT * FROM tasks")
    tasks = cur_sqlite.fetchall()
    
    id_map = {} # sqlite_id -> pg_id

    for task in tasks:
        # SQLite columns: id, title, status, priority, queen_owner, created_at, updated_at
        # Postgres columns: title, status, priority, queen_owner, created_at, updated_at
        cur_pg.execute(
            """
            INSERT INTO tasks (title, status, priority, queen_owner, created_at, updated_at)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                task['title'],
                task['status'],
                task['priority'],
                task['queen_owner'],
                task['created_at'],
                task['updated_at']
            )
        )
        new_id = cur_pg.fetchone()[0]
        id_map[task['id']] = new_id
        # print(f"Task {task['id']} -> {new_id}")

    print(f"Migrated {len(tasks)} tasks.")

    # Migrate Trajectories
    print("Migrating trajectories...")
    cur_sqlite.execute("SELECT * FROM trajectories")
    trajs = cur_sqlite.fetchall()

    for traj in trajs:
        # SQLite columns: id, task_id, steps_json, success_score, model_used, created_at
        # Postgres columns: task_id, steps_json, success_score, model_used, created_at
        old_task_id = traj['task_id']
        if old_task_id in id_map:
            new_task_id = id_map[old_task_id]
            cur_pg.execute(
                """
                INSERT INTO trajectories (task_id, steps_json, success_score, model_used, created_at)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    new_task_id,
                    traj['steps_json'], # Keep as string/json - PG adapter handles JSON/JSONB if passed as string? Or Dict? 
                                        # Usually string is fine for JSONB. Or adapter handles dict.
                                        # SQLite stores it as string.
                    traj['success_score'],
                    traj['model_used'],
                    traj.keys().__contains__('created_at') and traj['created_at'] or None # Handle missing created_at in old schema?
                )
            )
        else:
            print(f"Warning: Trajectory {traj['id']} references missing task {old_task_id}")

    print(f"Migrated {len(trajs)} trajectories.")

    conn_pg.commit()
    conn_pg.close()
    conn_sqlite.close()
    print("Migration complete!")

if __name__ == "__main__":
    migrate()
