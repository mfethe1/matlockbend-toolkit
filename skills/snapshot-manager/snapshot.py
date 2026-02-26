import argparse
import sqlite3
import hashlib
import os
import shutil
from datetime import datetime

DB_PATH = "self_improvement/tasks.db"
SNAPSHOTS_DIR = "self_improvement/snapshots"
AUDIT_LOG = "self_improvement/AUDIT_LOG.md"

def init():
    # Ensure dirs exist
    os.makedirs(SNAPSHOTS_DIR, exist_ok=True)
    # Ensure tables exist
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            agent TEXT,
            file_path TEXT,
            content_hash TEXT,
            snapshot_path TEXT
        )
    """)
    conn.commit()
    conn.close()

def capture(file_path, agent):
    if not os.path.exists(file_path):
        print(f"Error: File {file_path} not found.")
        return

    with open(file_path, 'rb') as f:
        content = f.read()
    
    content_hash = hashlib.sha256(content).hexdigest()
    snapshot_filename = f"{content_hash}.snap"
    snapshot_path = os.path.join(SNAPSHOTS_DIR, snapshot_filename)

    # Save content if new
    if not os.path.exists(snapshot_path):
        with open(snapshot_path, 'wb') as f:
            f.write(content)
        print(f"Saved snapshot to {snapshot_path}")
    else:
        print(f"Snapshot {snapshot_path} already exists (deduplicated).")

    # DB Record
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO snapshots (timestamp, agent, file_path, content_hash, snapshot_path)
        VALUES (?, ?, ?, ?, ?)
    """, (datetime.now().isoformat(), agent, file_path, content_hash, snapshot_path))
    snap_id = cursor.lastrowid
    conn.commit()
    conn.close()

    # Audit Log
    log_entry = f"[{datetime.now().isoformat()}] SNAPSHOT: Agent={agent} File={file_path} Hash={content_hash[:8]} ID={snap_id}\n"
    with open(AUDIT_LOG, 'a') as f:
        f.write(log_entry)
    
    print(f"Captured snapshot {snap_id} for {file_path}")

def list_snapshots(file_path):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    if file_path:
        cursor.execute("SELECT * FROM snapshots WHERE file_path = ? ORDER BY timestamp DESC", (file_path,))
    else:
        cursor.execute("SELECT * FROM snapshots ORDER BY timestamp DESC LIMIT 20")
    
    rows = cursor.fetchall()
    conn.close()
    
    print(f"{'ID':<5} {'Timestamp':<25} {'Agent':<10} {'File':<30} {'Hash':<10}")
    print("-" * 85)
    for row in rows:
        # id, timestamp, agent, file_path, content_hash, snapshot_path
        print(f"{row[0]:<5} {row[1]:<25} {row[2]:<10} {row[3]:<30} {row[4][:8]:<10}")

def restore(snapshot_id, force):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM snapshots WHERE id = ?", (snapshot_id,))
    row = cursor.fetchone()
    conn.close()

    if not row:
        print(f"Snapshot {snapshot_id} not found.")
        return

    # id, timestamp, agent, file_path, content_hash, snapshot_path
    _, _, _, file_path, _, snapshot_path = row

    if os.path.exists(file_path) and not force:
        print(f"Error: {file_path} exists. Use --force to overwrite.")
        return

    shutil.copy(snapshot_path, file_path)
    print(f"Restored {file_path} from snapshot {snapshot_id}.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Manage snapshots.")
    parser.add_argument("--action", choices=["capture", "list", "restore"], required=True)
    parser.add_argument("--file", help="File path")
    parser.add_argument("--agent", help="Agent name (e.g., Rosie)", default="Unknown")
    parser.add_argument("--id", type=int, help="Snapshot ID for restore")
    parser.add_argument("--force", action="store_true", help="Force overwrite on restore")

    args = parser.parse_args()
    init()

    if args.action == "capture":
        if not args.file:
            print("Error: --file required for capture.")
        else:
            capture(args.file, args.agent)
    elif args.action == "list":
        list_snapshots(args.file)
    elif args.action == "restore":
        if not args.id:
            print("Error: --id required for restore.")
        else:
            restore(args.id, args.force)
