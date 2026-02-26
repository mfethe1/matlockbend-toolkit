"""Simple run throttling for cron-like scripts.

Problem: even with cron scheduling, retries or manual runs can cause bursts.

This helper persists last-run timestamps to a small JSON file and can be used in
combination with `utils.lock.file_lock`.

Design goals:
- tiny dependency surface
- safe under concurrent processes when used *inside* a lock

Usage:
    from utils.throttle import should_run, mark_ran

    if not should_run(state_path, min_interval_s=300):
        return {"skipped": True, "reason": "throttled"}
    ... do work ...
    mark_ran(state_path)
"""

from __future__ import annotations

import json
import os
import time
from typing import Any


def _read_json(path: str) -> dict[str, Any]:
    try:
        with open(path, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}
    except Exception:
        return {}


def should_run(state_path: str, *, min_interval_s: float) -> bool:
    """Return True if enough time has elapsed since last run.

    If the last run recorded `ok: false`, we allow an immediate retry even if the
    minimum interval hasn't elapsed. This prevents a single crash/timeout from
    silencing a scanner for the rest of the interval.
    """
    os.makedirs(os.path.dirname(state_path), exist_ok=True)

    state = _read_json(state_path)

    # Fast retry on failure.
    if state.get("ok") is False:
        return True

    last_ts = float(state.get("last_ts") or 0.0)
    now = time.time()
    return (now - last_ts) >= float(min_interval_s)


def mark_ran(state_path: str, *, extra: dict[str, Any] | None = None) -> None:
    """Persist 'last_ts' (and optional extra fields)."""
    os.makedirs(os.path.dirname(state_path), exist_ok=True)

    state: dict[str, Any] = {"last_ts": time.time()}
    if extra:
        state.update(extra)

    tmp = state_path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f, indent=2)
    os.replace(tmp, state_path)
