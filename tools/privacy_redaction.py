#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re

PERSONAL_EMAIL_RE = re.compile(r"\b(?![A-Za-z0-9._%+-]+@(?:protelynx\.ai)\b)[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"\+?\d[\d\-\s()]{7,}\d")
DOLLAR_RE = re.compile(r"\$\s?\d[\d,]*(?:\.\d{2})?")


def redact_outbound(text: str, allow_work_domain: bool = True) -> dict:
    out = text
    hits = []

    if allow_work_domain:
        def _sub_email(m: re.Match) -> str:
            val = m.group(0)
            if val.lower().endswith("@protelynx.ai"):
                return val
            hits.append("personal_email")
            return "[REDACTED_EMAIL]"

        out = PERSONAL_EMAIL_RE.sub(_sub_email, out)
    else:
        if PERSONAL_EMAIL_RE.search(out):
            hits.append("email")
        out = PERSONAL_EMAIL_RE.sub("[REDACTED_EMAIL]", out)

    if PHONE_RE.search(out):
        hits.append("phone")
    out = PHONE_RE.sub("[REDACTED_PHONE]", out)

    if DOLLAR_RE.search(out):
        hits.append("dollar_amount")
    out = DOLLAR_RE.sub("[REDACTED_AMOUNT]", out)

    return {"text": out, "hits": sorted(set(hits))}


def main() -> int:
    ap = argparse.ArgumentParser(description="Outbound PII redaction")
    ap.add_argument("--text", required=True)
    ap.add_argument("--block-work-domain", action="store_true")
    args = ap.parse_args()
    res = redact_outbound(args.text, allow_work_domain=not args.block_work_domain)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
