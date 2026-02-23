#!/usr/bin/env bash
# Macklemore Memory Audit - audits confidence/supersession/expiry hygiene
# Run: bash agents/macklemore/scripts/memory_audit.sh
set -euo pipefail

REPORT_FILE="agents/macklemore/memory_audit_report.md"
NOW=$(date '+%Y-%m-%d %H:%M')

echo "# Memory Audit — $NOW" > "$REPORT_FILE"
echo "" >> "$REPORT_FILE"

python3 - "$REPORT_FILE" <<'PY'
from pathlib import Path
from datetime import date, timedelta
import re
import sys

report = Path(sys.argv[1])
root = Path.cwd()
paths = [root / "MEMORY.md"] + sorted((root / "memory").glob("*.md"))

confidence_re = re.compile(r"\[CONFIDENCE:\s*(high|medium|low)\]", re.IGNORECASE)
expires_re = re.compile(r"\[EXPIRES:\s*([0-9]{4}-[0-9]{2}-[0-9]{2})\]", re.IGNORECASE)
supersedes_re = re.compile(r"\[SUPERSEDES:\s*([^\]]+)\]", re.IGNORECASE)

expired = []
expiring_soon = []
low_conf = []
missing_confidence = []
missing_supersedes = []

entry_like = re.compile(r"^\s*[-*]\s+|^\s*\d+[.)]\s+")
ignore_prefixes = ("#", "```", ">")

today = date.today()
soon_cutoff = today + timedelta(days=3)

for p in paths:
    if not p.exists():
        continue
    lines = p.read_text(errors="ignore").splitlines()
    for i, line in enumerate(lines, start=1):
        s = line.strip()
        if not s or s.startswith(ignore_prefixes):
            continue

        conf = confidence_re.search(line)
        exp = expires_re.search(line)
        sup = supersedes_re.search(line)

        if conf and conf.group(1).lower() == "low":
            low_conf.append((p, i, line.strip()))

        if exp:
            try:
                d = date.fromisoformat(exp.group(1))
                if d < today:
                    expired.append((p, i, d.isoformat(), line.strip()))
                elif d <= soon_cutoff:
                    expiring_soon.append((p, i, d.isoformat(), line.strip()))
            except ValueError:
                pass

        # Audit likely memory entries lacking mandatory confidence tag
        if entry_like.search(line) and not conf and ("[EXPIRES:" in line or "[SUPERSEDES:" in line):
            missing_confidence.append((p, i, line.strip()))

        # If entry has confidence/expiry but no supersedes tag, flag for hygiene review
        if entry_like.search(line) and (conf or exp) and not sup:
            missing_supersedes.append((p, i, line.strip()))

with report.open("a") as out:
    out.write("## Summary\n")
    out.write(f"- files_scanned: {sum(1 for p in paths if p.exists())}\n")
    out.write(f"- expired_tags: {len(expired)}\n")
    out.write(f"- expiring_soon(<=3d): {len(expiring_soon)}\n")
    out.write(f"- low_confidence_entries: {len(low_conf)}\n")
    out.write(f"- missing_confidence_candidates: {len(missing_confidence)}\n")
    out.write(f"- missing_supersedes_candidates: {len(missing_supersedes)}\n")

    out.write("\n## Expired Tags\n")
    if expired:
        for p, i, d, line in expired[:25]:
            out.write(f"- {p.relative_to(root)}:{i} | expired={d} | {line}\n")
    else:
        out.write("- none\n")

    out.write("\n## Expiring Soon (<=3 days)\n")
    if expiring_soon:
        for p, i, d, line in expiring_soon[:25]:
            out.write(f"- {p.relative_to(root)}:{i} | expires={d} | {line}\n")
    else:
        out.write("- none\n")

    out.write("\n## Low Confidence Entries\n")
    if low_conf:
        for p, i, line in low_conf[:25]:
            out.write(f"- {p.relative_to(root)}:{i} | {line}\n")
    else:
        out.write("- none\n")

    out.write("\n## Missing Confidence Tag (Candidates)\n")
    if missing_confidence:
        for p, i, line in missing_confidence[:25]:
            out.write(f"- {p.relative_to(root)}:{i} | {line}\n")
    else:
        out.write("- none\n")

    out.write("\n## Missing [SUPERSEDES] Tag (Candidates)\n")
    if missing_supersedes:
        for p, i, line in missing_supersedes[:25]:
            out.write(f"- {p.relative_to(root)}:{i} | {line}\n")
    else:
        out.write("- none\n")
PY

echo "Audit complete. Report generated at $REPORT_FILE"
