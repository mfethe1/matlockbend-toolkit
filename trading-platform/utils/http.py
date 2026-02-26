"""HTTP utilities for API clients.

Goals:
- Gentle rate limiting (avoid bursty cron traffic)
- Basic retries w/ exponential backoff for transient failures
- Low-overhead instrumentation (request count, retries, 429s, latency)

Keep it simple + dependency-light (requests ships with urllib3).
"""

from __future__ import annotations

import json
import os
import time
import threading
from collections import deque
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import requests

try:
    # requests vendored dependency
    from urllib3.util.retry import Retry
except Exception:  # pragma: no cover
    Retry = None


@dataclass
class RateLimitConfig:
    """Token-bucket-ish limiter: enforce minimum interval between calls."""

    min_interval_s: float = 0.0


class SimpleRateLimiter:
    def __init__(self, cfg: RateLimitConfig):
        self.cfg = cfg
        self._lock = threading.Lock()
        self._next_ok_ts = 0.0

    def wait(self):
        if self.cfg.min_interval_s <= 0:
            return
        with self._lock:
            now = time.time()
            if now < self._next_ok_ts:
                time.sleep(self._next_ok_ts - now)
            self._next_ok_ts = time.time() + self.cfg.min_interval_s


@dataclass
class HttpMetricsConfig:
    client_name: str
    flush_every_n: int = 25
    flush_interval_s: float = 60.0
    max_latency_samples: int = 400
    # Defaults to shared agent-coordination folder when present; falls back to local.
    log_dir: str | None = None


class HttpMetrics:
    """Tiny in-process HTTP metrics logger.

    Writes append-only JSONL snapshots so it's easy to trend later.

    Note: many trading cron runs are short and may make <flush_every_n calls.
    Call `flush()` at the end of a job if you want a guaranteed snapshot.
    """

    def __init__(self, cfg: HttpMetricsConfig):
        self.cfg = cfg
        self._lock = threading.Lock()

        self._req = 0
        self._retries = 0
        self._429 = 0
        self._lat_sum = 0.0
        self._lat_samples = deque(maxlen=cfg.max_latency_samples)

        self._since_flush = 0
        self._last_flush_ts = time.time()

        self._path = self._resolve_log_path()
        self._path.parent.mkdir(parents=True, exist_ok=True)

    def _resolve_log_path(self) -> Path:
        day = datetime.now().strftime("%Y-%m-%d")

        if self.cfg.log_dir:
            base = Path(self.cfg.log_dir).expanduser()
        else:
            # Prefer the shared drive location if it exists.
            candidates = [
                Path("/Volumes/EDrive-1/Projects/agent-coordination/research"),
                Path("/Volumes/EDrive/Projects/agent-coordination/research"),
                Path("~/EDrive-mount/Projects/agent-coordination/research").expanduser(),
            ]
            base = next((p for p in candidates if p.exists()), Path.cwd() / "agent-coordination" / "research")

        return base / f"http_metrics_{day}.jsonl"

    def record(self, *, status_code: int | None, elapsed_s: float, retries: int = 0):
        with self._lock:
            self._req += 1
            self._retries += int(retries or 0)
            if status_code == 429:
                self._429 += 1

            self._lat_sum += float(elapsed_s)
            self._lat_samples.append(float(elapsed_s))

            self._since_flush += 1

            now = time.time()
            if (
                self._since_flush >= self.cfg.flush_every_n
                or (now - self._last_flush_ts) >= self.cfg.flush_interval_s
            ):
                self._flush_locked(now)

    def flush(self):
        """Force a metrics snapshot write (if there were any requests)."""
        with self._lock:
            self._flush_locked(time.time())

    def _flush_locked(self, now_ts: float):
        if self._req <= 0:
            return

        avg = self._lat_sum / max(self._req, 1)
        p95 = None
        if self._lat_samples:
            s = sorted(self._lat_samples)
            idx = int(0.95 * (len(s) - 1))
            p95 = s[idx]

        payload = {
            "ts": datetime.now().isoformat(timespec="seconds"),
            "client": self.cfg.client_name,
            "requests": self._req,
            "retries": self._retries,
            "http_429": self._429,
            "latency_avg_s": round(avg, 6),
            "latency_p95_s": (round(p95, 6) if p95 is not None else None),
        }

        with self._path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(payload) + "\n")

        self._since_flush = 0
        self._last_flush_ts = now_ts


def _extract_retry_count(resp: requests.Response) -> int:
    try:
        r = getattr(resp, "raw", None)
        retries = getattr(r, "retries", None)
        hist = getattr(retries, "history", None)
        return int(len(hist) if hist is not None else 0)
    except Exception:
        return 0


def build_retrying_session(
    *,
    total: int = 3,
    backoff_factor: float = 0.5,
    status_forcelist: tuple[int, ...] = (429, 500, 502, 503, 504),
    allowed_methods: tuple[str, ...] = ("GET", "POST"),
    metrics: HttpMetrics | None = None,
) -> requests.Session:
    """Create a requests.Session with urllib3 Retry if available.

    If `metrics` is provided, wraps request() to record status/latency/retries.
    """

    s = requests.Session()

    if Retry is not None:
        retry = Retry(
            total=total,
            connect=total,
            read=total,
            status=total,
            backoff_factor=backoff_factor,
            status_forcelist=status_forcelist,
            allowed_methods={m.upper() for m in allowed_methods},
            raise_on_status=False,
            respect_retry_after_header=True,
        )

        adapter = requests.adapters.HTTPAdapter(max_retries=retry)
        s.mount("http://", adapter)
        s.mount("https://", adapter)

    if metrics is not None:
        _orig_request = s.request

        def _wrapped_request(method, url, **kwargs):  # type: ignore[no-untyped-def]
            t0 = time.perf_counter()
            resp = None
            try:
                resp = _orig_request(method, url, **kwargs)
                return resp
            finally:
                elapsed = time.perf_counter() - t0
                status = getattr(resp, "status_code", None)
                retries = _extract_retry_count(resp) if resp is not None else 0
                metrics.record(status_code=status, elapsed_s=elapsed, retries=retries)

        s.request = _wrapped_request  # type: ignore[assignment]

    return s
