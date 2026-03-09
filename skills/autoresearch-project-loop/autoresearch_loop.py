#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
import textwrap
from datetime import datetime, timezone
from pathlib import Path


def ts() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def run(cmd: str, cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd,
        cwd=str(cwd),
        shell=True,
        text=True,
        capture_output=True,
    )


def build_agent_command(agent: str, prompt: str) -> str:
    quoted = shlex.quote(prompt)
    if agent == "codex":
        return f"codex exec --full-auto {quoted}"
    if agent == "claude":
        return f"claude --permission-mode bypassPermissions --print {quoted}"
    if agent == "opencode":
        return f"opencode run {quoted}"
    raise ValueError(f"Unsupported agent: {agent}")


def main() -> int:
    p = argparse.ArgumentParser(description="Run autoresearch-style improvement loops on a repo")
    p.add_argument("--repo", required=True, help="Target repository path")
    p.add_argument("--agent", default="codex", choices=["codex", "claude", "opencode"])
    p.add_argument("--iterations", type=int, default=3)
    p.add_argument("--verify", default="", help="Verification command (optional)")
    p.add_argument("--charter", default="AUTORESEARCH.md", help="Repo-relative charter file")
    args = p.parse_args()

    repo = Path(args.repo).expanduser().resolve()
    if not repo.exists() or not (repo / ".git").exists():
        print(f"[error] repo must exist and be a git checkout: {repo}", file=sys.stderr)
        return 2

    charter_path = repo / args.charter
    if not charter_path.exists():
        print(f"[error] missing charter file: {charter_path}", file=sys.stderr)
        return 2

    charter = charter_path.read_text(encoding="utf-8")

    run_dir = repo / ".autoresearch" / "runs"
    run_dir.mkdir(parents=True, exist_ok=True)
    run_file = run_dir / f"{ts()}.jsonl"

    for i in range(1, args.iterations + 1):
        prompt = textwrap.dedent(
            f"""
            You are running iteration {i}/{args.iterations} in an autoresearch-style loop.
            Mission and rules:
            {charter}

            Execute exactly one small, high-impact, reversible change in this repository.
            After implementation, run verification command (if provided): {args.verify or '[none]'}

            Output format requirements:
            1) What you changed (2-5 bullets)
            2) Verification result
            3) Risks/rollback note
            Keep it concise.
            """
        ).strip()

        agent_cmd = build_agent_command(args.agent, prompt)
        agent_res = run(agent_cmd, repo)

        verify_res = None
        if args.verify:
            verify_res = run(args.verify, repo)

        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "iteration": i,
            "agent": args.agent,
            "agent_command": agent_cmd,
            "agent_exit_code": agent_res.returncode,
            "agent_stdout": agent_res.stdout[-12000:],
            "agent_stderr": agent_res.stderr[-8000:],
            "verify_command": args.verify,
            "verify_exit_code": None if verify_res is None else verify_res.returncode,
            "verify_stdout": "" if verify_res is None else verify_res.stdout[-12000:],
            "verify_stderr": "" if verify_res is None else verify_res.stderr[-8000:],
            "status": "ok"
            if (agent_res.returncode == 0 and (verify_res is None or verify_res.returncode == 0))
            else "failed",
        }

        with run_file.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")

        status = record["status"]
        print(f"[{i}/{args.iterations}] {status}")

    print(f"\nRun log: {run_file}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
