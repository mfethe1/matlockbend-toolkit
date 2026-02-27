#!/usr/bin/env python3
"""Self-improvement council checks.

Each council emits structured output + a markdown artifact.
- platform_health_review: cron reliability/code/test hygiene heuristics
- security_review: basic secret/token/config hygiene scan
- innovation_scout: code-quality and automation opportunity scan
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import pathlib
import re
import subprocess
from typing import List

ROOT = pathlib.Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "self-improvement" / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)


def _run(cmd: List[str]) -> str:
    result = subprocess.run(
        cmd,
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    return result.stdout.strip() or f"(exit {result.returncode}, no output)"


def _now() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


def _safe_grep(pattern: str, globs: List[str]) -> str:
    args = ["grep", "-R", "-n", "-I", pattern, *globs]
    return _run(args)


def platform_health_review() -> str:
    lines = []
    status = _run(["git", "status", "--short"])
    lines.append(f"### Git status\n```\n{status}\n```\n")

    cron_hint = (_run(["find", "/Volumes/Edrive/Projects/agent-coordination", "-name", "*.sh", "-o", "-name", "*.py"])
                 if os.path.isdir("/Volumes/Edrive/Projects/agent-coordination") else "Edrive unavailable")
    lines.append(f"### Coordination path check\n{cron_hint[:2000]}\n")

    test_cmd = "[ -f scripts/run_tests.sh ] && ./scripts/run_tests.sh --collect-only"
    lines.append(f"### Smoke command check\n`{test_cmd}`\n")
    return "\n".join(lines)


def security_review() -> str:
    bad_patterns = [
        r"(?i)openai[_-]?api[_-]?key\s*=\s*['\"][^'\"]+['\"]",
        r"(?i)aws[_-]?secret[_-]?access[_-]?key",
        r"(?i)password\s*=\s*['\"][^'\"]+['\"]",
    ]

    hits = []
    for gp in ["README.md", "scripts", "memu-oss", "SOUL.md", "HEARTBEAT.md", "AGENTS.md", "IDENTITY.md", "MEMORY.md"]:
        p = ROOT / gp
        if not p.exists():
            continue
        if p.is_file():
            try:
                txt = p.read_text(errors="ignore")
            except Exception:
                continue
            for pattern in bad_patterns:
                if re.search(pattern, txt):
                    hits.append(f"{gp}: potential secret token leak pattern")
                    break

    if not hits:
        hits.append("No obvious hardcoded-secrets patterns in core files.")
    return "\n".join([f"- {h}" for h in hits])


def innovation_scout() -> str:
    todo_hits = _safe_grep(r"TODO\|FIXME\|XXX", [str(ROOT / "memu-oss"), str(ROOT / "scripts")])
    pycache_hits = _run(["find", str(ROOT / "memu-oss"), "-type", "d", "-name", "__pycache__"]) 
    return (
        "### TODO/FIXME hotspots\n"
        f"```\n{todo_hits[:6000]}\n```\n"
        f"### Refactor opportunities\n- High TODO/FIXME density in repository indicates automation debt.\n"
        f"- Temp directory cleanup note: {pycache_hits or 'No large __pycache__ tree' }\n"
    )


def write_report(name: str, body: str) -> str:
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    out = REPORT_DIR / f"{stamp}-{name}.md"
    out.write_text(f"# {name.replace('_', ' ').title()}\nGenerated: {_now()}\n\n{body}\n", encoding="utf-8")
    return str(out)


def run_all() -> None:
    print("Running self-improvement councils")
    outputs = {
        "platform_health_review": write_report("platform_health_review", platform_health_review()),
        "security_review": write_report("security_review", security_review()),
        "innovation_scout": write_report("innovation_scout", innovation_scout()),
    }
    for name, path in outputs.items():
        print(f"[{name}] {path}")


def run_one(name: str) -> None:
    if name == "platform":
        print(write_report("platform_health_review", platform_health_review()))
    elif name == "security":
        print(write_report("security_review", security_review()))
    elif name == "innovation":
        print(write_report("innovation_scout", innovation_scout()))
    else:
        raise SystemExit(f"Unknown council: {name}")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("council", nargs="?", choices=["all", "platform", "security", "innovation"], default="all")
    args = p.parse_args()

    if args.council == "all":
        run_all()
    else:
        run_one(args.council)


if __name__ == "__main__":
    main()
