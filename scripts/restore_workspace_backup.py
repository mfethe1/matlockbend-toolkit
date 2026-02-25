#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import pathlib
import shutil
import subprocess
import tarfile
import tempfile


def latest_local(out_dir: pathlib.Path) -> pathlib.Path | None:
    files = sorted(out_dir.glob("workspace-backup-*.tar.gz.gpg"), key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0] if files else None


def run(cmd: list[str]) -> None:
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if proc.returncode != 0:
        raise RuntimeError(proc.stdout)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="/Users/mfethe/openclaw-shared/workspace/backups/workspace")
    ap.add_argument("--backup-file", default="")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--passphrase-env", default="BACKUP_PASSPHRASE")
    args = ap.parse_args()

    out_dir = pathlib.Path(args.out_dir)
    if args.list:
        for p in sorted(out_dir.glob("workspace-backup-*.tar.gz.gpg"), key=lambda p: p.stat().st_mtime, reverse=True):
            print(p)
        return 0

    backup = pathlib.Path(args.backup_file) if args.backup_file else latest_local(out_dir)
    if not backup:
        raise RuntimeError("No backup file found")

    passphrase = os.getenv(args.passphrase_env)
    if not passphrase:
        raise RuntimeError(f"Missing env {args.passphrase_env}")

    with tempfile.TemporaryDirectory(prefix="restore-workspace-") as td:
        td_path = pathlib.Path(td)
        tar_path = td_path / "restore.tar.gz"
        run([
            "gpg", "--batch", "--yes", "--pinentry-mode", "loopback", "--passphrase", passphrase,
            "-o", str(tar_path), "-d", str(backup)
        ])

        with tarfile.open(tar_path, "r:gz") as tf:
            tf.extractall(td_path)

        manifest = json.loads((td_path / "manifest.json").read_text(encoding="utf-8"))

        for f in manifest.get("files", []):
            src = td_path / "data" / f["relative_path"]
            dst = pathlib.Path(f["absolute_path"])
            print(f"{src} -> {dst}")
            if args.force:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)

    if args.preview and not args.force:
        print("Preview complete. Re-run with --force to restore.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
