#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tarfile
from typing import List

DB_EXTS = {".db", ".sqlite", ".sqlite3"}


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def discover_files(workspace: pathlib.Path) -> List[pathlib.Path]:
    found: List[pathlib.Path] = []
    for p in workspace.rglob("*"):
        if not p.is_file():
            continue
        if any(part in {".git", "node_modules", ".venv", "venv", "__pycache__"} for part in p.parts):
            continue
        if p.suffix.lower() in DB_EXTS or p.suffix.lower() == ".jsonl":
            found.append(p)
    return found


def run(cmd: list[str]) -> None:
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Command failed ({proc.returncode}): {' '.join(cmd)}\n{proc.stdout}")


def prune_local(out_dir: pathlib.Path, keep: int) -> None:
    backups = sorted(out_dir.glob("workspace-backup-*.tar.gz.gpg"), key=lambda p: p.stat().st_mtime, reverse=True)
    for old in backups[keep:]:
        old.unlink(missing_ok=True)


def prune_remote(remote: str, keep: int) -> None:
    lsf = subprocess.run(["rclone", "lsf", remote, "--files-only"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if lsf.returncode != 0:
        return
    names = sorted([n.strip() for n in lsf.stdout.splitlines() if n.strip() and n.endswith('.tar.gz.gpg')], reverse=True)
    for old in names[keep:]:
        subprocess.run(["rclone", "deletefile", f"{remote.rstrip('/')}/{old}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", default="/Users/mfethe/openclaw-shared/workspace")
    ap.add_argument("--out-dir", default="/Users/mfethe/openclaw-shared/workspace/backups/workspace")
    ap.add_argument("--keep", type=int, default=7)
    ap.add_argument("--remote", default=os.getenv("BACKUP_REMOTE", ""))
    ap.add_argument("--passphrase-env", default="BACKUP_PASSPHRASE")
    args = ap.parse_args()

    workspace = pathlib.Path(args.workspace).resolve()
    out_dir = pathlib.Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    files = discover_files(workspace)
    ts = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    staging = out_dir / f"staging-{ts}"
    data_dir = staging / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    manifest = {
        "created_at": ts,
        "workspace": str(workspace),
        "files": [],
    }

    for src in files:
        rel = src.relative_to(workspace)
        dst = data_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        manifest["files"].append(
            {
                "absolute_path": str(src),
                "relative_path": str(rel),
                "size": src.stat().st_size,
                "mtime": src.stat().st_mtime,
                "sha256": sha256_file(src),
            }
        )

    (staging / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    tar_path = out_dir / f"workspace-backup-{ts}.tar.gz"
    with tarfile.open(tar_path, "w:gz") as tf:
        tf.add(staging / "manifest.json", arcname="manifest.json")
        tf.add(data_dir, arcname="data")

    passphrase = os.getenv(args.passphrase_env)
    if not passphrase:
        raise RuntimeError(f"Missing encryption passphrase env: {args.passphrase_env}")

    enc_path = pathlib.Path(str(tar_path) + ".gpg")
    run([
        "gpg", "--batch", "--yes", "--pinentry-mode", "loopback", "--passphrase", passphrase,
        "--symmetric", "--cipher-algo", "AES256", "-o", str(enc_path), str(tar_path)
    ])

    tar_path.unlink(missing_ok=True)
    shutil.rmtree(staging, ignore_errors=True)

    if args.remote:
        run(["rclone", "copy", str(enc_path), args.remote])
        prune_remote(args.remote, args.keep)

    prune_local(out_dir, args.keep)

    print(json.dumps({"ok": True, "backup": str(enc_path), "files": len(files), "remote": args.remote or None}))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as e:
        print(json.dumps({"ok": False, "error": str(e)}))
        raise
