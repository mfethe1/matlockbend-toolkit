#!/usr/bin/env python3
"""
Topic Research Skill (any domain).
Usage:
  python3 topic_research_skill.py "topic text" <url1> <url2> ...

It extracts key points from links and generates:
- claims/evidence matrix
- implementation checklist
- experiments list
"""
import subprocess, sys, pathlib, datetime

if len(sys.argv) < 3:
    print("Usage: topic_research_skill.py \"topic\" <url1> <url2> ...")
    sys.exit(1)

topic = sys.argv[1]
urls = sys.argv[2:]
out_dir = pathlib.Path("/Users/mfethe/openclaw-shared/workspace/research")
out_dir.mkdir(parents=True, exist_ok=True)

def run(cmd):
    p = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if p.returncode == 0:
        return p.stdout.strip()
    return p.stderr.strip()

rows = []
for u in urls:
    txt = run(f'summarize "{u}" --extract-only --max-output-tokens 900')
    rows.append((u, txt[:1600]))

now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
report = [f"# Topic Research Brief\n", f"Topic: {topic}\n", f"Generated: {now}\n"]

report.append("## Source Notes\n")
for i, (u, txt) in enumerate(rows, 1):
    report.append(f"### Source {i}: {u}\n- Summary:\n> {txt[:900]}\n")

report.append("## Claims vs Evidence\n")
report.append("- Claim quality buckets: High / Medium / Low\n")
report.append("- Keep claims only when backed by explicit mechanism + risk controls\n")

report.append("## Implementation Checklist\n")
report.append("1. Convert claims into concrete rules\n")
report.append("2. Add risk rails (position size, stop logic, no-chase rule)\n")
report.append("3. Define pass/fail gates and expected R:R\n")
report.append("4. Backtest or paper test before full deployment\n")
report.append("5. Log outcomes to memory for iterative improvement\n")

report.append("## Experiments (next 5)\n")
report.append("- Exp 1: baseline strategy\n")
report.append("- Exp 2: baseline + flow filter\n")
report.append("- Exp 3: baseline + ORB gate\n")
report.append("- Exp 4: baseline + expected move gate\n")
report.append("- Exp 5: full stack with risk cap\n")

path = out_dir / f"topic_research_{datetime.date.today()}.md"
path.write_text("\n".join(report))
print(path)
