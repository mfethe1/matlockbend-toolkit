"""Simple cross-process lock helper.

Goal: prevent overlapping cron runs (esp. hourly scanners) from stepping on each other.

Uses fcntl.flock (works on macOS/Linux). Lock is released on process exit.
"""

from __future__ import annotations

import os
import time
from contextlib import contextmanager

import fcntl


class LockBusy(RuntimeError):
    pass


@contextmanager
def file_lock(lock_path: str, *, timeout_s: float = 0.0, poll_s: float = 0.25):
    """Acquire an exclusive lock on a file.

    Args:
        lock_path: path to lock file (parent dirs created)
        timeout_s: how long to wait before giving up (0 = no wait)
        poll_s: poll interval while waiting

    Raises:
        LockBusy: if lock couldn't be acquired within timeout
    """

    os.makedirs(os.path.dirname(lock_path), exist_ok=True)

    # Open in append mode so file exists; keep fd open for lifetime of lock.
    f = open(lock_path, "a")

    start = time.time()
    while True:
        try:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            break
        except BlockingIOError:
            if timeout_s <= 0:
                f.close()
                raise LockBusy(f"Lock busy: {lock_path}")
            if (time.time() - start) >= timeout_s:
                f.close()
                raise LockBusy(f"Lock busy after {timeout_s}s: {lock_path}")
            time.sleep(poll_s)

    try:
        # Write PID + timestamp for visibility/debugging.
        try:
            f.seek(0)
            f.truncate(0)
            f.write(f"pid={os.getpid()} ts={time.time()}\n")
            f.flush()
        except Exception:
            pass
        yield
    finally:
        try:
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
        finally:
            f.close()
