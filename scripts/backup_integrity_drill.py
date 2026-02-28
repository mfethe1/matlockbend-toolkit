#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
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


def resolve_passphrase(env_name: str) -> str | None:
    # 1) direct env
    v = os.getenv(env_name)
    if v:
        return v

    # 2) workspace .env fallback
    env_file = pathlib.Path("/Users/mfethe/openclaw-shared/workspace/.env")
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, val = line.split("=", 1)
            if k.strip() == env_name and val.strip():
                return val.strip().strip('"').strip("'")

    # 3) SECRETS.md fallback (key: value or key=value)
    secrets_file = pathlib.Path("/Users/mfethe/openclaw-shared/workspace/SECRETS.md")
    if secrets_file.exists():
        text = secrets_file.read_text(encoding="utf-8", errors="ignore")
        m = re.search(rf"(?im)^\s*{re.escape(env_name)}\s*[:=]\s*(.+?)\s*$", text)
        if m:
            return m.group(1).strip().strip('"').strip("'")

    # 4) ~/.openclaw/backup_passphrase fallback
    state_file = pathlib.Path.home() / ".openclaw" / "backup_passphrase"
    if state_file.exists():
        return state_file.read_text(encoding="utf-8", errors="ignore").strip()

    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="/Users/mfethe/openclaw-shared/workspace/backups/workspace")
    ap.add_argument("--passphrase-env", default="BACKUP_PASSPHRASE")
    args = ap.parse_args()

    root = pathlib.Path(__file__).resolve().parent.parent
    # If using local fallback resolution, inject it into env so preflight passes
    resolved = resolve_passphrase(args.passphrase_env)
    if resolved:
        os.environ[args.passphrase_env] = resolved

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

    passphrase = resolve_passphrase(args.passphrase_env)
    if not passphrase:
        raise RuntimeError(f"Missing env {args.passphrase_env} (and no fallback found in .env/SECRETS.md)")

    with tempfile.TemporaryDirectory(prefix="backup-drill-") as td:
        td_path = pathlib.Path(td)
        tar_path = td_path / "drill.tar.gz"

        # Try GPG first
        proc = subprocess.run([
            "gpg", "--batch", "--yes", "--pinentry-mode", "loopback", "--passphrase", passphrase,
            "-o", str(tar_path), "-d", str(backup)
        ], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        
        # If GPG fails, try OpenSSL fallback (backup_workspace.py falls back to openssl if gpg is missing)
        if proc.returncode != 0 and "no valid OpenPGP data found" in proc.stdout:
            proc = subprocess.run([
                "openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-salt",
                "-in", str(backup), "-out", str(tar_path), "-pass", f"pass:{passphrase}"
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
