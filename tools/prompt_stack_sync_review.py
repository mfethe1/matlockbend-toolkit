#!/usr/bin/env python3
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

ROOT = Path("/Users/mfethe/openclaw-shared/workspace")
CLAUDE = ROOT / "prompt_stacks/claude"
GPT = ROOT / "prompt_stacks/gpt"
OUT = ROOT / "artifacts/prompt_stack_sync"

REQUIRED = ["AGENTS.md", "SOUL.md", "IDENTITY.md", "USER.md", "TOOLS.md", "HEARTBEAT.md", "MEMORY.md"]
FACT_RE = re.compile(r"^FACT:([^=]+)=(.*)$", re.M)


def read_facts(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    return {k.strip(): v.strip() for k, v in FACT_RE.findall(text)}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    ts = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")

    coverage_issues = []
    fact_issues = []

    for fn in REQUIRED:
        c = CLAUDE / fn
        g = GPT / fn
        if not c.exists() or not g.exists():
            coverage_issues.append({"file": fn, "claude_exists": c.exists(), "gpt_exists": g.exists()})
            continue

        cf = read_facts(c)
        gf = read_facts(g)

        keys = sorted(set(cf.keys()) | set(gf.keys()))
        diffs = []
        for k in keys:
            if cf.get(k) != gf.get(k):
                diffs.append({"key": k, "claude": cf.get(k), "gpt": gf.get(k)})
        if diffs:
            fact_issues.append({"file": fn, "diffs": diffs})

    status = "ok" if not coverage_issues and not fact_issues else "mismatch"
    report = {
        "status": status,
        "generated_at": ts,
        "coverage_issues": coverage_issues,
        "fact_issues": fact_issues,
    }

    json_path = OUT / f"sync_review_{ts}.json"
    md_path = OUT / f"sync_review_{ts}.md"
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    lines = [f"# Prompt Stack Sync Review ({ts})", f"Status: **{status}**", ""]
    if coverage_issues:
        lines.append("## Coverage issues")
        for x in coverage_issues:
            lines.append(f"- {x['file']}: claude={x['claude_exists']} gpt={x['gpt_exists']}")
    if fact_issues:
        lines.append("## Operational fact mismatches")
        for issue in fact_issues:
            lines.append(f"- {issue['file']}")
            for d in issue["diffs"]:
                lines.append(f"  - {d['key']}: claude='{d['claude']}' gpt='{d['gpt']}'")
    if not coverage_issues and not fact_issues:
        lines.append("No discrepancies found.")

    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"status": status, "json_report": str(json_path), "md_report": str(md_path)}, indent=2))
    return 0 if status == "ok" else 2


if __name__ == "__main__":
    raise SystemExit(main())
