#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import shlex
import shutil
import subprocess
import sys
import textwrap
from datetime import datetime, timezone
from pathlib import Path


def ts() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def run(cmd: str, cwd: Path, timeout: int | None = None) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(
            cmd,
            cwd=str(cwd),
            shell=True,
            text=True,
            capture_output=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout or ""
        stderr = exc.stderr or ""
        if isinstance(stdout, bytes):
            stdout = stdout.decode("utf-8", errors="replace")
        if isinstance(stderr, bytes):
            stderr = stderr.decode("utf-8", errors="replace")
        return subprocess.CompletedProcess(
            args=cmd,
            returncode=124,
            stdout=stdout,
            stderr=(stderr + f"\n[timeout] command exceeded {timeout}s").strip(),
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


def required_cli(agent: str) -> str:
    return {
        "codex": "codex",
        "claude": "claude",
        "opencode": "opencode",
    }[agent]


def git_output(repo: Path, args: list[str]) -> str:
    res = subprocess.run(
        ["git", *args],
        cwd=str(repo),
        text=True,
        capture_output=True,
    )
    if res.returncode != 0:
        return ""
    return res.stdout.strip()


def main() -> int:
    p = argparse.ArgumentParser(description="Run autoresearch-style improvement loops on a repo")
    p.add_argument("--repo", required=True, help="Target repository path")
    p.add_argument("--agent", default="codex", choices=["codex", "claude", "opencode"])
    p.add_argument("--iterations", type=int, default=3)
    p.add_argument("--verify", default="", help="Verification command (optional)")
    p.add_argument("--charter", default="AUTORESEARCH.md", help="Repo-relative charter file")
    p.add_argument("--agent-timeout", type=int, default=900, help="Per-iteration agent timeout in seconds")
    p.add_argument("--verify-timeout", type=int, default=600, help="Verification timeout in seconds")
    p.add_argument("--stop-on-failure", action="store_true", help="Stop after the first failed iteration")
    args = p.parse_args()

    repo = Path(args.repo).expanduser().resolve()
    if not repo.exists() or not (repo / ".git").exists():
        print(f"[error] repo must exist and be a git checkout: {repo}", file=sys.stderr)
        return 2

    cli = required_cli(args.agent)
    if shutil.which(cli) is None:
        print(f"[error] required agent CLI not found in PATH: {cli}", file=sys.stderr)
        return 2

    charter_path = repo / args.charter
    if not charter_path.exists():
        print(f"[error] missing charter file: {charter_path}", file=sys.stderr)
        return 2

    charter = charter_path.read_text(encoding="utf-8")

    branch = git_output(repo, ["rev-parse", "--abbrev-ref", "HEAD"])
    dirty = git_output(repo, ["status", "--short"])
    if branch == "main":
        print("[warn] repository is on main; use a feature branch before promoting changes", file=sys.stderr)
    if dirty:
        print("[warn] repository has uncommitted changes before the loop starts", file=sys.stderr)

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
            Stay within the charter scope and do not change secrets, credentials, or destructive production settings.
            After implementation, run verification command (if provided): {args.verify or '[none]'}

            Output format requirements:
            1) What you changed (2-5 bullets)
            2) Verification result
            3) Risks/rollback note
            Keep it concise.
            """
        ).strip()

        agent_cmd = build_agent_command(args.agent, prompt)
        agent_res = run(agent_cmd, repo, timeout=args.agent_timeout)

        verify_res = None
        if args.verify:
            verify_res = run(args.verify, repo, timeout=args.verify_timeout)

        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "iteration": i,
            "agent": args.agent,
            "agent_cli": cli,
            "agent_command": agent_cmd,
            "agent_timeout_seconds": args.agent_timeout,
            "agent_exit_code": agent_res.returncode,
            "agent_stdout": agent_res.stdout[-12000:],
            "agent_stderr": agent_res.stderr[-8000:],
            "verify_command": args.verify,
            "verify_timeout_seconds": args.verify_timeout if args.verify else None,
            "verify_exit_code": None if verify_res is None else verify_res.returncode,
            "verify_stdout": "" if verify_res is None else verify_res.stdout[-12000:],
            "verify_stderr": "" if verify_res is None else verify_res.stderr[-8000:],
            "branch": branch,
            "dirty_start": bool(dirty),
            "status": "ok"
            if (agent_res.returncode == 0 and (verify_res is None or verify_res.returncode == 0))
            else "failed",
        }

        with run_file.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")

        status = record["status"]
        print(f"[{i}/{args.iterations}] {status}")
        if status != "ok" and args.stop_on_failure:
            print("[stop] halting after first failed iteration")
            break

    print(f"\nRun log: {run_file}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
