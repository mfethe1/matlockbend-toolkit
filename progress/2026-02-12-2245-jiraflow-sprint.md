# 2026-02-12 22:45 — JiraFlow — 15-min sprint

## Goal
Fix recurring EDrive mount permission issues on the Mac mini so agents can read/write `/Volumes/EDrive` without sudo (unblocks JiraFlow + shared coordination access).

## Shipped
- Added helper script: `scripts/mount_edrive.sh`
  - Mounts SMB share to `/Volumes/EDrive` (default) with `uid=501,gid=20,dir_mode=0755,file_mode=0644`
  - Safe idempotent behavior: exits cleanly if already mounted
- Updated `TOOLS.md` with the **preferred** mount command + helper script usage.

## Tests
- `bash -n scripts/mount_edrive.sh` (syntax check)

## Commit
- `27e59c4` — "Add EDrive mount helper with correct uid/gid permissions"

## Next
- Optional: add `scripts/unmount_edrive.sh` + a quick `mount` verification command (e.g., `ls -la /Volumes/EDrive/Projects`).
