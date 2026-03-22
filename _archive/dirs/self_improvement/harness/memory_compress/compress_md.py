#!/usr/bin/env python3
"""compress_md.py

Surgical, local-only Markdown compressor.

Goal: produce a shorter, retrieval-friendly version of a Markdown file while
preserving structure + key bullet facts.

Heuristics (intentionally simple / no ML):
- Preserve headings.
- Prefer bullet lines and key:value lines.
- Drop code fences by default.
- Drop very long paragraphs; keep first sentence.
- Redact obvious secrets if they look like API keys/tokens.

Usage:
  python3 compress_md.py input.md output.md --max-lines 400

Exit codes:
  0 success
  2 input missing
"""

from __future__ import annotations

import argparse
import os
import re
from pathlib import Path

RE_FENCE = re.compile(r"^```")
RE_HEADING = re.compile(r"^(#{1,6})\s+")
RE_BULLET = re.compile(r"^\s*([-*+]\s+)")
# conservative secret-ish detectors
RE_SECRETISH = re.compile(
    r"(?i)(api\s*[_-]?\s*key|secret|token|auth\s*[_-]?\s*token|password|webhook\s*[_-]?\s*secret|sid)"  # label
)
RE_LONG_RANDOM = re.compile(r"\b[A-Za-z0-9_\-]{24,}\b")


def redact_secrets(line: str) -> str:
    """Best-effort redaction.

    If the line looks like a credential (label + long random-ish blob), replace the
    blob with <REDACTED> while preserving surrounding formatting.
    """
    if not (RE_SECRETISH.search(line) and RE_LONG_RANDOM.search(line)):
        return line

    # Prefer redacting inside backticks if present.
    if "`" in line:
        line = re.sub(r"(`)([^`]{8,})(`)", r"\1<REDACTED>\3", line)
        return line

    # Fallback: redact after ':' on same line.
    line = re.sub(r"(:\s*)(\S+)", r"\1<REDACTED>", line)
    return line


def first_sentence(text: str) -> str:
    # keep up to first period/question/exclamation, capped.
    m = re.search(r"(.{1,240}?[.!?])\s", text)
    if m:
        return m.group(1)
    return text[:240].rstrip()


def compress_lines(lines: list[str], max_lines: int) -> list[str]:
    out: list[str] = []
    in_fence = False

    for raw in lines:
        line = raw.rstrip("\n")

        if RE_FENCE.match(line.strip()):
            in_fence = not in_fence
            continue
        if in_fence:
            continue

        if not line.strip():
            # keep at most one blank line between kept blocks
            if out and out[-1] != "":
                out.append("")
            continue

        # headings always kept
        if RE_HEADING.match(line):
            out.append(line)
            continue

        # keep bullets
        if RE_BULLET.match(line):
            out.append(redact_secrets(line))
            continue

        # keep key:value-ish short lines
        if ":" in line and len(line) <= 200:
            # avoid keeping random prose with colon; bias toward label-like prefixes
            prefix = line.split(":", 1)[0]
            if 2 <= len(prefix) <= 40 and re.match(r"^[A-Za-z0-9 _()/.-]+$", prefix):
                out.append(redact_secrets(line))
                continue

        # Otherwise: keep a shortened sentence only if it's not too short (noise)
        if len(line) >= 60:
            out.append(redact_secrets(first_sentence(line)))

        if len(out) >= max_lines:
            break

    # trim trailing blank line
    while out and out[-1] == "":
        out.pop()

    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--max-lines", type=int, default=450)
    args = ap.parse_args()

    in_path = Path(args.input)
    out_path = Path(args.output)

    if not in_path.exists():
        print(f"Input not found: {in_path}")
        return 2

    text = in_path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines(True)

    compressed = compress_lines(lines, max_lines=args.max_lines)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(compressed) + "\n", encoding="utf-8")

    in_kb = os.path.getsize(in_path) / 1024
    out_kb = os.path.getsize(out_path) / 1024
    print(f"Wrote {out_path} ({out_kb:.1f}KB) from {in_path} ({in_kb:.1f}KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
