#!/usr/bin/env python3
"""JiraFlow environment sanity checker.

Quick win: prevent broken deploys by validating that required environment variables
are present before starting the API/worker.

Usage:
  python scripts/check_env.py --template backend.env.staging.template
  python scripts/check_env.py --template backend.env.staging.template --dotenv .env

Exit codes:
  0 OK
  1 Missing required vars
  2 Invalid args / parse error
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Tuple


ASSIGN_RE = re.compile(r"^(?P<key>[A-Z0-9_]+)=(?P<val>.*)$")


def parse_dotenv(path: Path) -> Dict[str, str]:
    env: Dict[str, str] = {}
    if not path.exists():
        raise FileNotFoundError(str(path))

    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = ASSIGN_RE.match(line)
        if not m:
            continue
        key = m.group("key")
        val = m.group("val").strip()
        # Strip simple quotes; keep escaped newlines in private keys.
        if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
            val = val[1:-1]
        env[key] = val
    return env


def required_from_template(template_path: Path) -> List[str]:
    """Treat empty assignments (KEY=) in a template as required.

    Notes:
      - Some templates use a single preferred provider key (e.g. Anthropic) but the
        code supports alternatives (e.g. OpenAI). We exclude those here and enforce
        them via explicit "either-or" logic in main().
    """
    required: List[str] = []
    exclude = {"AI_ANTHROPIC_API_KEY", "AI_OPENAI_API_KEY"}

    for raw in template_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = ASSIGN_RE.match(line)
        if not m:
            continue
        key = m.group("key")
        if key in exclude:
            continue
        val = m.group("val")
        # Required if empty or quoted-empty
        if val == "" or val in ('""', "''"):
            required.append(key)
    return required


def first_present(keys: Iterable[str], env: Dict[str, str]) -> Tuple[str | None, str | None]:
    for k in keys:
        v = env.get(k)
        if v is not None and str(v).strip() != "":
            return k, v
    return None, None


def main() -> int:
    p = argparse.ArgumentParser(description="Validate required env vars for JiraFlow")
    p.add_argument("--template", required=True, help="Template file to infer required vars")
    p.add_argument("--dotenv", help="Optional .env file to load (in addition to process env)")
    p.add_argument("--print", dest="do_print", action="store_true", help="Print resolved values (redacts secrets)")
    args = p.parse_args()

    template_path = Path(args.template).expanduser().resolve()
    if not template_path.exists():
        print(f"Template not found: {template_path}", file=sys.stderr)
        return 2

    env: Dict[str, str] = dict(os.environ)
    if args.dotenv:
        dotenv_path = Path(args.dotenv).expanduser().resolve()
        try:
            env.update(parse_dotenv(dotenv_path))
        except FileNotFoundError:
            print(f".env not found: {dotenv_path}", file=sys.stderr)
            return 2

    required = required_from_template(template_path)

    missing: List[str] = []
    for key in required:
        if env.get(key) is None or str(env.get(key, "")).strip() == "":
            missing.append(key)

    # Additional pragmatic requirements (template leaves these commented):
    # - DB connection
    db_key, _ = first_present(["DB_URL", "DATABASE_URL"], env)
    if not db_key:
        missing.append("DB_URL|DATABASE_URL")

    # - Redis connection (worker relies on it)
    redis_key, _ = first_present(["REDIS_URL"], env)
    if not redis_key:
        missing.append("REDIS_URL")

    # - AI provider: at least one key (allow either Anthropic OR OpenAI)
    ai_key, _ = first_present(["AI_ANTHROPIC_API_KEY", "AI_OPENAI_API_KEY"], env)
    if not ai_key:
        missing.append("AI_ANTHROPIC_API_KEY|AI_OPENAI_API_KEY")
    else:
        # If the template listed AI_ANTHROPIC_API_KEY as "required", relax it when OpenAI is used.
        if ai_key == "AI_OPENAI_API_KEY" and "AI_ANTHROPIC_API_KEY" in missing:
            missing = [m for m in missing if m != "AI_ANTHROPIC_API_KEY"]

    if missing:
        print("[check_env] Missing required environment variables:")
        for k in sorted(set(missing)):
            print(f"  - {k}")
        print("\nTip: Railway -> Service -> Variables should include these.")
        return 1

    print("[check_env] OK: required environment variables appear to be set.")

    if args.do_print:
        def redact(k: str, v: str) -> str:
            if any(s in k for s in ["SECRET", "TOKEN", "PRIVATE", "KEY"]):
                if len(v) <= 8:
                    return "***"
                return v[:4] + "…" + v[-4:]
            return v

        keys_to_show = sorted(set(required + ["DB_URL", "DATABASE_URL", "REDIS_URL", "AI_ANTHROPIC_API_KEY", "AI_OPENAI_API_KEY"]))
        for k in keys_to_show:
            if k in env and str(env[k]).strip() != "":
                print(f"{k}={redact(k, str(env[k]))}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
