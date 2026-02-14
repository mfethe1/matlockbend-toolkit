"""Tiny environment-file loader.

Many trading scripts run under cron where the shell environment is minimal.
We support loading simple KEY=VALUE lines from a couple well-known .env files
without overriding existing environment variables.

Security: never log values; only keys.
"""

from __future__ import annotations

import os
from typing import Iterable


def load_simple_env_files(paths: Iterable[str]) -> None:
    """Load environment variables from KEY=VALUE files.

    - Ignores blank lines and comments (# ...)
    - Does not override variables already present in os.environ
    - Accepts quoted values (single or double)
    """

    for path in paths:
        try:
            if not path or not os.path.exists(path):
                continue

            with open(path, "r") as f:
                for raw in f:
                    line = raw.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    k, v = line.split("=", 1)
                    k = k.strip()
                    v = v.strip().strip('"').strip("'")
                    if k and k not in os.environ:
                        os.environ[k] = v
        except Exception:
            # Intentionally best-effort; cron shouldn't fail due to env loading.
            continue
