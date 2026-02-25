#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import subprocess
import tarfile
import tempfile


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def latest_local(out_dir: pathlib.Path) -> pathlib.Path | None:
    files = sorted(out_dir.glob("workspace-backup-*.tar.gz.gpg"), key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0] if files else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="/Users/mfethe/openclaw-shared/workspace/backups/workspace")
    ap.add_argument("--passphrase-env", default="BACKUP_PASSPHRASE")
    args = ap.parse_args()

    root = pathlib.Path(__file__).resolve().parent.parent
    preflight = subprocess.run(
        [
            "python3",
            str(root / "scripts" / "cron_preflight.py"),
            "--manifest",
            str(root / "scripts" / "cron_env_manifest.json"),
            "--job",
            "backup_integrity_drill",
            "--json",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if preflight.returncode != 0:
        raise RuntimeError(preflight.stdout.strip() or preflight.stderr.strip() or "cron preflight failed")

    backup = latest_local(pathlib.Path(args.out_dir))
    if not backup:
        raise RuntimeError("No backup found")

    passphrase = os.getenv(args.passphrase_env)
    if not passphrase:
        raise RuntimeError(f"Missing env {args.passphrase_env}")

    with tempfile.TemporaryDirectory(prefix="backup-drill-") as td:
        td_path = pathlib.Path(td)
        tar_path = td_path / "drill.tar.gz"
        proc = subprocess.run([
            "gpg", "--batch", "--yes", "--pinentry-mode", "loopback", "--passphrase", passphrase,
            "-o", str(tar_path), "-d", str(backup)
        ], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if proc.returncode != 0:
            raise RuntimeError(proc.stdout)

        with tarfile.open(tar_path, "r:gz") as tf:
            tf.extractall(td_path)

        manifest_path = td_path / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        bad = []
        for f in manifest.get("files", []):
            p = td_path / "data" / f["relative_path"]
            if not p.exists() or sha256_file(p) != f["sha256"]:
                bad.append(f["relative_path"])

    print(json.dumps({"ok": len(bad) == 0, "backup": str(backup), "checked": len(manifest.get('files', [])), "mismatches": bad[:20]}))
    return 0 if not bad else 2


if __name__ == "__main__":
    raise SystemExit(main())
