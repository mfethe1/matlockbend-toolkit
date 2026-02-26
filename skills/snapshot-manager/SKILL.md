# snapshot-manager Skill

## Description
Manage critical state snapshots for "Hybrid Snapshotting" (DB + Markdown Audit Logs).
This skill captures the current state of critical files (MEMORY.md, HEARTBEAT.md, AGENTS.md, etc.) and stores them in a local SQLite database and an audit log file.

Use this when:
- You are debugging inconsistent agent state.
- You want to verify what changed and when.
- You need a historical record of file contents.

## Dependencies
- python3
- sqlite3

## Usage
Run the snapshot tool:
```bash
python3 skills/snapshot-manager/snapshot.py --action capture --file <path> --agent <agent_name>
```

View snapshot history:
```bash
python3 skills/snapshot-manager/snapshot.py --action list --file <path>
```

Restore a snapshot:
```bash
python3 skills/snapshot-manager/snapshot.py --action restore --id <snapshot_id> --force
```

## Configuration
- `db_path`: `self_improvement/tasks.db`
- `audit_log`: `self_improvement/AUDIT_LOG.md`
- `snapshots_dir`: `self_improvement/snapshots/`

## Notes
- Snapshots are immutable (content-addressed by SHA256).
- Audit log is append-only.
- Use `snapshot_path` to verify file integrity.
