#!/usr/bin/env python3
"""SkillRL-Lite distiller.

Goal: turn noisy daily logs into a compact SkillBank:
- general skills
- task-specific skills
- failure lessons

This is a conservative first pass: it *extracts* candidate bullets and writes them
into markdown files; humans (or agents) can refine later.

We intentionally avoid API calls here so it can run offline; later we can add an
LLM-powered mode.
"""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
MEMORY_DIR = ROOT / "memory"
AGENT_COORD = ROOT / "agent-coordination"
OUT_DIR = Path(__file__).resolve().parent / "skillbank"


def slug(s: str) -> str:
    s = s.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


def ensure_dirs() -> None:
    (OUT_DIR / "general").mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "tasks").mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "failures").mkdir(parents=True, exist_ok=True)


def read_text(p: Path) -> str:
    if not p.exists():
        return ""
    return p.read_text(encoding="utf-8", errors="ignore")


def extract_candidates(text: str) -> tuple[list[str], list[str]]:
    """Return (wins, failures) bullet candidates from log-like text."""
    wins: list[str] = []
    fails: list[str] = []

    for line in text.splitlines():
        l = line.strip()
        if not l:
            continue
        # naive heuristics
        if re.search(r"\b(done|shipped|sent|fixed|implemented|completed)\b", l, re.I):
            wins.append(l)
        if re.search(r"\b(fail|error|bug|blocked|stuck|quota|unauthorized)\b", l, re.I):
            fails.append(l)

    # de-dupe while preserving order
    def dedupe(xs: list[str]) -> list[str]:
        seen = set()
        out = []
        for x in xs:
            if x in seen:
                continue
            seen.add(x)
            out.append(x)
        return out

    return dedupe(wins)[:30], dedupe(fails)[:30]


def write_skill(path: Path, title: str, bullets: list[str]) -> None:
    if not bullets:
        return
    if not path.exists():
        path.write_text(f"# {title}\n\n", encoding="utf-8")

    existing = path.read_text(encoding="utf-8")
    to_add = [b for b in bullets if b not in existing]
    if not to_add:
        return

    with path.open("a", encoding="utf-8") as f:
        f.write("\n## New signals\n")
        for b in to_add:
            f.write(f"- {b}\n")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="YYYY-MM-DD (defaults to today)")
    args = ap.parse_args()

    d = date.fromisoformat(args.date) if args.date else date.today()

    ensure_dirs()

    # Inputs
    day_log = MEMORY_DIR / f"{d.isoformat()}.md"
    backlog = AGENT_COORD / "BACKLOG.md"

    text = "\n".join([
        "# BACKLOG\n" + read_text(backlog),
        f"# DAILY LOG {d.isoformat()}\n" + read_text(day_log),
    ])

    wins, fails = extract_candidates(text)

    # Outputs (very basic mapping)
    write_skill(OUT_DIR / "general" / "execution.md", "Execution (do it, don’t discuss it)", wins)
    write_skill(OUT_DIR / "failures" / "ops-blockers.md", "Ops blockers / failure lessons", fails)

    print(f"Distilled {len(wins)} win-signals and {len(fails)} failure-signals from {d.isoformat()}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
