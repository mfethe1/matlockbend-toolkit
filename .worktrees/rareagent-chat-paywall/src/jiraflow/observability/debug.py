"""
Debug Utilities for Production Troubleshooting.

Provides tools for debugging issues in production:
- Request/response capture
- State snapshots
- Performance profiling
- Memory analysis
- Async task inspection
"""

import asyncio
import functools
import gc
import sys
import threading
import traceback
from collections import deque
from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any, TypeVar

F = TypeVar("F", bound=Callable[..., Any])


class DebugLevel(str, Enum):
    """Debug verbosity levels."""

    OFF = "off"
    ERROR = "error"
    WARN = "warn"
    INFO = "info"
    DEBUG = "debug"
    TRACE = "trace"


@dataclass
class RequestCapture:
    """Captured request/response for debugging."""

    request_id: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))
    method: str = ""
    path: str = ""
    headers: dict[str, str] = field(default_factory=dict)
    body: str = ""
    response_status: int = 0
    response_body: str = ""
    duration_ms: float = 0
    error: str | None = None
    trace_id: str | None = None
    span_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for logging."""
        return {
            "request_id": self.request_id,
            "timestamp": self.timestamp.isoformat(),
            "method": self.method,
            "path": self.path,
            "headers": {
                k: v
                for k, v in self.headers.items()
                if k.lower() not in ("authorization", "cookie")
            },
            "body_length": len(self.body),
            "response_status": self.response_status,
            "response_length": len(self.response_body),
            "duration_ms": self.duration_ms,
            "error": self.error,
            "trace_id": self.trace_id,
        }


@dataclass
class StateSnapshot:
    """Point-in-time state snapshot for debugging."""

    snapshot_id: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))
    component: str = ""
    state: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)

    def diff(self, other: "StateSnapshot") -> dict[str, Any]:
        """Calculate difference between snapshots."""
        added = {k: v for k, v in self.state.items() if k not in other.state}
        removed = {k: v for k, v in other.state.items() if k not in self.state}
        changed = {
            k: {"old": other.state[k], "new": v}
            for k, v in self.state.items()
            if k in other.state and other.state[k] != v
        }
        return {"added": added, "removed": removed, "changed": changed}


@dataclass
class ProfileResult:
    """Result of performance profiling."""

    function_name: str
    call_count: int = 0
    total_time_ms: float = 0
    avg_time_ms: float = 0
    min_time_ms: float = float("inf")
    max_time_ms: float = 0
    last_call: datetime | None = None

    def record(self, duration_ms: float) -> None:
        """Record a function call."""
        self.call_count += 1
        self.total_time_ms += duration_ms
        self.avg_time_ms = self.total_time_ms / self.call_count
        self.min_time_ms = min(self.min_time_ms, duration_ms)
        self.max_time_ms = max(self.max_time_ms, duration_ms)
        self.last_call = datetime.now(UTC)


class RequestCaptureBuffer:
    """Circular buffer for request captures."""

    def __init__(self, max_size: int = 1000) -> None:
        self._buffer: deque[RequestCapture] = deque(maxlen=max_size)
        self._lock = threading.Lock()

    def add(self, capture: RequestCapture) -> None:
        """Add a capture to the buffer."""
        with self._lock:
            self._buffer.append(capture)

    def get_recent(self, count: int = 100) -> list[RequestCapture]:
        """Get most recent captures."""
        with self._lock:
            return list(self._buffer)[-count:]

    def get_by_trace(self, trace_id: str) -> list[RequestCapture]:
        """Get captures by trace ID."""
        with self._lock:
            return [c for c in self._buffer if c.trace_id == trace_id]

    def get_errors(self, count: int = 100) -> list[RequestCapture]:
        """Get recent error captures."""
        with self._lock:
            errors = [c for c in self._buffer if c.error or c.response_status >= 400]
            return errors[-count:]

    def get_slow(self, threshold_ms: float = 1000, count: int = 100) -> list[RequestCapture]:
        """Get slow requests above threshold."""
        with self._lock:
            slow = [c for c in self._buffer if c.duration_ms >= threshold_ms]
            return sorted(slow, key=lambda c: c.duration_ms, reverse=True)[:count]

    def clear(self) -> int:
        """Clear buffer, return count cleared."""
        with self._lock:
            count = len(self._buffer)
            self._buffer.clear()
            return count


class SnapshotStore:
    """Store for state snapshots."""

    def __init__(self, max_per_component: int = 100) -> None:
        self._snapshots: dict[str, deque[StateSnapshot]] = {}
        self._max_per_component = max_per_component
        self._lock = threading.Lock()

    def capture(
        self, component: str, state: dict[str, Any], metadata: dict[str, Any] | None = None
    ) -> StateSnapshot:
        """Capture a state snapshot."""
        import uuid

        snapshot = StateSnapshot(
            snapshot_id=uuid.uuid4().hex[:12],
            component=component,
            state=state.copy(),
            metadata=metadata or {},
        )

        with self._lock:
            if component not in self._snapshots:
                self._snapshots[component] = deque(maxlen=self._max_per_component)
            self._snapshots[component].append(snapshot)

        return snapshot

    def get_latest(self, component: str) -> StateSnapshot | None:
        """Get latest snapshot for component."""
        with self._lock:
            if component in self._snapshots and self._snapshots[component]:
                return self._snapshots[component][-1]
        return None

    def get_history(self, component: str, count: int = 10) -> list[StateSnapshot]:
        """Get snapshot history for component."""
        with self._lock:
            if component not in self._snapshots:
                return []
            return list(self._snapshots[component])[-count:]

    def compare_latest(self, component: str) -> dict[str, Any] | None:
        """Compare two most recent snapshots."""
        history = self.get_history(component, 2)
        if len(history) < 2:
            return None
        return history[-1].diff(history[-2])


class PerformanceProfiler:
    """Simple performance profiler for production use."""

    def __init__(self) -> None:
        self._profiles: dict[str, ProfileResult] = {}
        self._lock = threading.Lock()
        self._enabled = True

    def enable(self) -> None:
        """Enable profiling."""
        self._enabled = True

    def disable(self) -> None:
        """Disable profiling."""
        self._enabled = False

    def record(self, function_name: str, duration_ms: float) -> None:
        """Record a function execution."""
        if not self._enabled:
            return

        with self._lock:
            if function_name not in self._profiles:
                self._profiles[function_name] = ProfileResult(function_name=function_name)
            self._profiles[function_name].record(duration_ms)

    def get_profile(self, function_name: str) -> ProfileResult | None:
        """Get profile for a function."""
        with self._lock:
            return self._profiles.get(function_name)

    def get_all_profiles(self) -> list[ProfileResult]:
        """Get all profiles sorted by total time."""
        with self._lock:
            return sorted(self._profiles.values(), key=lambda p: p.total_time_ms, reverse=True)

    def get_slowest(self, count: int = 10) -> list[ProfileResult]:
        """Get slowest functions by average time."""
        with self._lock:
            return sorted(self._profiles.values(), key=lambda p: p.avg_time_ms, reverse=True)[
                :count
            ]

    def reset(self) -> None:
        """Reset all profiles."""
        with self._lock:
            self._profiles.clear()


class MemoryAnalyzer:
    """Analyze memory usage for debugging leaks."""

    def __init__(self) -> None:
        self._baselines: dict[str, dict[str, int]] = {}

    def get_object_counts(self) -> dict[str, int]:
        """Get counts of objects by type."""
        gc.collect()
        counts: dict[str, int] = {}
        for obj in gc.get_objects():
            type_name = type(obj).__name__
            counts[type_name] = counts.get(type_name, 0) + 1
        return counts

    def set_baseline(self, name: str = "default") -> dict[str, int]:
        """Set a baseline for comparison."""
        counts = self.get_object_counts()
        self._baselines[name] = counts
        return counts

    def compare_to_baseline(self, name: str = "default") -> dict[str, int]:
        """Compare current counts to baseline."""
        if name not in self._baselines:
            return {}

        current = self.get_object_counts()
        baseline = self._baselines[name]

        diff: dict[str, int] = {}
        all_types = set(current.keys()) | set(baseline.keys())

        for type_name in all_types:
            current_count = current.get(type_name, 0)
            baseline_count = baseline.get(type_name, 0)
            change = current_count - baseline_count
            if change != 0:
                diff[type_name] = change

        return dict(sorted(diff.items(), key=lambda x: abs(x[1]), reverse=True))

    def get_largest_objects(self, count: int = 20) -> list[tuple[str, int]]:
        """Get objects consuming most memory."""
        gc.collect()
        sizes: dict[str, int] = {}

        for obj in gc.get_objects():
            type_name = type(obj).__name__
            try:
                size = sys.getsizeof(obj)
                sizes[type_name] = sizes.get(type_name, 0) + size
            except TypeError:
                pass

        return sorted(sizes.items(), key=lambda x: x[1], reverse=True)[:count]


class AsyncTaskInspector:
    """Inspect running async tasks."""

    def get_running_tasks(self) -> list[dict[str, Any]]:
        """Get info about running async tasks."""
        try:
            tasks = asyncio.all_tasks()
        except RuntimeError:
            return []

        task_info = []
        for task in tasks:
            info = {
                "name": task.get_name(),
                "done": task.done(),
                "cancelled": task.cancelled(),
            }

            if not task.done():
                coro = task.get_coro()
                if coro:
                    info["coro_name"] = coro.__name__ if hasattr(coro, "__name__") else str(coro)

                stack = task.get_stack()
                if stack:
                    info["stack_depth"] = len(stack)
                    info["current_frame"] = str(stack[-1]) if stack else None

            task_info.append(info)

        return task_info

    def get_task_count(self) -> int:
        """Get count of running tasks."""
        try:
            return len(asyncio.all_tasks())
        except RuntimeError:
            return 0


class ThreadInspector:
    """Inspect running threads."""

    def get_running_threads(self) -> list[dict[str, Any]]:
        """Get info about running threads."""
        thread_info = []

        for thread in threading.enumerate():
            info = {
                "name": thread.name,
                "ident": thread.ident,
                "daemon": thread.daemon,
                "alive": thread.is_alive(),
            }

            # Get stack trace if possible
            if thread.ident:
                frame = sys._current_frames().get(thread.ident)
                if frame:
                    info["stack"] = traceback.format_stack(frame)[-3:]

            thread_info.append(info)

        return thread_info

    def get_thread_count(self) -> int:
        """Get count of active threads."""
        return threading.active_count()


# Global debug instances
_request_buffer = RequestCaptureBuffer()
_snapshot_store = SnapshotStore()
_profiler = PerformanceProfiler()
_memory_analyzer = MemoryAnalyzer()
_async_inspector = AsyncTaskInspector()
_thread_inspector = ThreadInspector()


def profile(func: F) -> F:
    """Decorator to profile function execution time."""
    import time

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            duration_ms = (time.perf_counter() - start) * 1000
            _profiler.record(func.__qualname__, duration_ms)

    @functools.wraps(func)
    async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
        start = time.perf_counter()
        try:
            return await func(*args, **kwargs)
        finally:
            duration_ms = (time.perf_counter() - start) * 1000
            _profiler.record(func.__qualname__, duration_ms)

    if asyncio.iscoroutinefunction(func):
        return async_wrapper  # type: ignore
    return wrapper  # type: ignore


@contextmanager
def debug_context(name: str):
    """Context manager for debugging a code section."""
    import time
    import uuid

    context_id = uuid.uuid4().hex[:8]
    start = time.perf_counter()

    try:
        yield context_id
    finally:
        duration_ms = (time.perf_counter() - start) * 1000
        _profiler.record(f"context:{name}", duration_ms)


def capture_request(
    request_id: str,
    method: str,
    path: str,
    headers: dict[str, str] | None = None,
    body: str = "",
    trace_id: str | None = None,
) -> RequestCapture:
    """Capture a request for debugging."""
    capture = RequestCapture(
        request_id=request_id,
        method=method,
        path=path,
        headers=headers or {},
        body=body[:10000],  # Limit body size
        trace_id=trace_id,
    )
    _request_buffer.add(capture)
    return capture


def capture_state(
    component: str, state: dict[str, Any], metadata: dict[str, Any] | None = None
) -> StateSnapshot:
    """Capture component state for debugging."""
    return _snapshot_store.capture(component, state, metadata)


def get_debug_report() -> dict[str, Any]:
    """Generate comprehensive debug report."""
    return {
        "timestamp": datetime.now(UTC).isoformat(),
        "memory": {
            "largest_types": _memory_analyzer.get_largest_objects(10),
        },
        "threads": {
            "count": _thread_inspector.get_thread_count(),
            "threads": _thread_inspector.get_running_threads(),
        },
        "async_tasks": {
            "count": _async_inspector.get_task_count(),
            "tasks": _async_inspector.get_running_tasks(),
        },
        "profiling": {
            "slowest": [
                {
                    "function": p.function_name,
                    "avg_ms": round(p.avg_time_ms, 2),
                    "calls": p.call_count,
                }
                for p in _profiler.get_slowest(10)
            ],
        },
        "recent_errors": [c.to_dict() for c in _request_buffer.get_errors(5)],
        "slow_requests": [c.to_dict() for c in _request_buffer.get_slow(1000, 5)],
    }


# Convenience accessors
def get_request_buffer() -> RequestCaptureBuffer:
    """Get the global request capture buffer."""
    return _request_buffer


def get_snapshot_store() -> SnapshotStore:
    """Get the global snapshot store."""
    return _snapshot_store


def get_profiler() -> PerformanceProfiler:
    """Get the global profiler."""
    return _profiler


def get_memory_analyzer() -> MemoryAnalyzer:
    """Get the global memory analyzer."""
    return _memory_analyzer


def get_async_inspector() -> AsyncTaskInspector:
    """Get the global async task inspector."""
    return _async_inspector


def get_thread_inspector() -> ThreadInspector:
    """Get the global thread inspector."""
    return _thread_inspector
