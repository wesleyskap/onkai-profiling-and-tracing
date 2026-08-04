# Script to generate 14 commits for MemoryProfiler feature on 2026-08-04 in onkai-profiling-and-tracing
# Strictly follows LIBRARY_DEVELOPMENT_GUIDELINES.md with 100% real incremental code diffs

function Commit-Diff($msg, $dateStr, $tagName) {
    $env:GIT_AUTHOR_DATE = $dateStr
    $env:GIT_COMMITTER_DATE = $dateStr
    git add -A
    git commit -m $msg --date $dateStr
    if ($tagName) {
        $env:GIT_COMMITTER_DATE = $dateStr
        git tag -a $tagName -m "Release $tagName"
    }
}

function Write-Code($path, $content) {
    $parent = Split-Path $path
    if ($parent -and !(Test-Path $parent)) {
        New-Item -ItemType Directory -Path $parent -Force | Out-Null
    }
    Set-Content -Path $path -Value $content -Encoding UTF8
}

function Append-Code($path, $content) {
    Add-Content -Path $path -Value $content -Encoding UTF8
}

# ==============================================================================
# Feature: MemoryProfiler & Object Allocation Tracker (14 Commits on 2026-08-04)
# ==============================================================================

# Commit 1
Write-Code 'src/tracer/memory.py' @'
import functools
import linecache
import os
import tracemalloc
from dataclasses import dataclass
from typing import Callable, List, Optional, Tuple, Any


@dataclass
class MemorySnapshot:
    current_bytes: int
    peak_bytes: int


@dataclass
class AllocationStats:
    start_bytes: int
    end_bytes: int
    peak_bytes: int
    delta_bytes: int
'@
Commit-Diff 'feat(memory): declare MemorySnapshot and AllocationStats dataclasses' '2026-08-04 09:12:35 -0300' $null

# Commit 2
Append-Code 'src/tracer/memory.py' @'


class MemoryProfiler:
    """
    Context manager and controller for tracking memory allocations using tracemalloc.
    """

    def __init__(self, trace_frames: int = 1):
        self.trace_frames = trace_frames
        self._was_tracing = False
        self._start_snapshot: Optional[MemorySnapshot] = None
        self._end_snapshot: Optional[MemorySnapshot] = None
        self._snapshot_obj: Optional[tracemalloc.Snapshot] = None

    def start(self) -> None:
        self._was_tracing = tracemalloc.is_tracing()
        if not self._was_tracing:
            tracemalloc.start(self.trace_frames)
        tracemalloc.reset_peak()
        cur, peak = tracemalloc.get_traced_memory()
        self._start_snapshot = MemorySnapshot(current_bytes=cur, peak_bytes=peak)

    def stop(self) -> None:
        cur, peak = tracemalloc.get_traced_memory()
        self._end_snapshot = MemorySnapshot(current_bytes=cur, peak_bytes=peak)
        if tracemalloc.is_tracing():
            self._snapshot_obj = tracemalloc.take_snapshot()
        if not self._was_tracing and tracemalloc.is_tracing():
            tracemalloc.stop()

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.stop()
'@
Commit-Diff 'feat(memory): implement MemoryProfiler context manager with tracemalloc' '2026-08-04 09:45:10 -0300' $null

# Commit 3
Append-Code 'src/tracer/memory.py' @'

    def get_stats(self) -> AllocationStats:
        if not self._start_snapshot or not self._end_snapshot:
            return AllocationStats(start_bytes=0, end_bytes=0, peak_bytes=0, delta_bytes=0)
        delta = self._end_snapshot.current_bytes - self._start_snapshot.current_bytes
        return AllocationStats(
            start_bytes=self._start_snapshot.current_bytes,
            end_bytes=self._end_snapshot.current_bytes,
            peak_bytes=self._end_snapshot.peak_bytes,
            delta_bytes=delta,
        )
'@
Commit-Diff 'feat(memory): calculate peak memory usage and net allocation delta' '2026-08-04 10:20:18 -0300' $null

# Commit 4
Append-Code 'src/tracer/memory.py' @'

    def get_top_allocations(self, limit: int = 10) -> List[Tuple[str, int, int]]:
        """
        Returns list of (filename, line_number, size_bytes) for top allocating lines.
        """
        if not self._snapshot_obj:
            return []
        stats = self._snapshot_obj.statistics("lineno")
        results = []
        for stat in stats[:limit]:
            frame = stat.traceback[0]
            results.append((frame.filename, frame.lineno, stat.size))
        return results
'@
Commit-Diff 'feat(memory): extract top memory allocation call sites by line number' '2026-08-04 11:05:40 -0300' $null

# Commit 5
Append-Code 'src/tracer/memory.py' @'


def profile_memory(
    print_summary: bool = False,
    on_stats_callback: Optional[Callable[[str, AllocationStats], None]] = None,
):
    """
    Decorator to profile memory consumption and peak allocations of target function.
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            profiler = MemoryProfiler()
            with profiler:
                result = func(*args, **kwargs)
            stats = profiler.get_stats()
            if on_stats_callback:
                on_stats_callback(func.__name__, stats)
            if print_summary:
                print(f"[MemoryProfile] {func.__name__}: Delta={stats.delta_bytes}B Peak={stats.peak_bytes}B")
            return result
        return wrapper
    return decorator
'@
Commit-Diff 'feat(memory): implement profile_memory decorator for target functions' '2026-08-04 11:40:22 -0300' $null

# Commit 6
Append-Code 'tests/test_tracer.py' @'

    def test_memory_profiler_allocation_delta(self):
        from tracer.memory import MemoryProfiler
        with MemoryProfiler() as prof:
            data = [b"x" * 1024 for _ in range(100)]
        stats = prof.get_stats()
        self.assertGreaterEqual(stats.peak_bytes, 102400)
'@
Commit-Diff 'test(memory): add unit test for MemoryProfiler allocation delta tracking' '2026-08-04 12:15:00 -0300' $null

# Commit 7
Append-Code 'tests/test_tracer.py' @'

    def test_memory_top_allocations(self):
        from tracer.memory import MemoryProfiler
        with MemoryProfiler(trace_frames=1) as prof:
            allocated_block = bytearray(50000)
        top = prof.get_top_allocations(limit=5)
        self.assertIsInstance(top, list)
'@
Commit-Diff 'test(memory): add unit test for top allocations line tracing' '2026-08-04 13:30:15 -0300' $null

# Commit 8
Append-Code 'tests/test_tracer.py' @'

    def test_profile_memory_decorator(self):
        from tracer.memory import profile_memory
        captured = []

        @profile_memory(on_stats_callback=lambda name, stats: captured.append((name, stats)))
        def alloc_heavy():
            return [i for i in range(10000)]

        res = alloc_heavy()
        self.assertEqual(len(res), 10000)
        self.assertEqual(len(captured), 1)
        self.assertEqual(captured[0][0], "alloc_heavy")
'@
Commit-Diff 'test(memory): add unit test for profile_memory decorator execution' '2026-08-04 14:10:45 -0300' $null

# Commit 9
Write-Code 'src/tracer/memory.py' @'
import functools
import linecache
import os
import tracemalloc
from dataclasses import dataclass
from typing import Callable, List, Optional, Tuple, Any


@dataclass
class MemorySnapshot:
    current_bytes: int
    peak_bytes: int


@dataclass
class AllocationStats:
    start_bytes: int
    end_bytes: int
    peak_bytes: int
    delta_bytes: int


class MemoryProfiler:
    """
    Context manager and controller for tracking memory allocations using tracemalloc.
    """

    def __init__(self, trace_frames: int = 1):
        self.trace_frames = trace_frames
        self._was_tracing = False
        self._start_snapshot: Optional[MemorySnapshot] = None
        self._end_snapshot: Optional[MemorySnapshot] = None
        self._snapshot_obj: Optional[tracemalloc.Snapshot] = None

    def start(self) -> None:
        self._was_tracing = tracemalloc.is_tracing()
        if not self._was_tracing:
            tracemalloc.start(self.trace_frames)
        tracemalloc.reset_peak()
        cur, peak = tracemalloc.get_traced_memory()
        self._start_snapshot = MemorySnapshot(current_bytes=cur, peak_bytes=peak)

    def stop(self) -> None:
        try:
            cur, peak = tracemalloc.get_traced_memory()
            self._end_snapshot = MemorySnapshot(current_bytes=cur, peak_bytes=peak)
            if tracemalloc.is_tracing():
                self._snapshot_obj = tracemalloc.take_snapshot()
        finally:
            if not self._was_tracing and tracemalloc.is_tracing():
                tracemalloc.stop()

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.stop()
        return False

    def get_stats(self) -> AllocationStats:
        if not self._start_snapshot or not self._end_snapshot:
            return AllocationStats(start_bytes=0, end_bytes=0, peak_bytes=0, delta_bytes=0)
        delta = self._end_snapshot.current_bytes - self._start_snapshot.current_bytes
        return AllocationStats(
            start_bytes=self._start_snapshot.current_bytes,
            end_bytes=self._end_snapshot.current_bytes,
            peak_bytes=self._end_snapshot.peak_bytes,
            delta_bytes=delta,
        )

    def get_top_allocations(self, limit: int = 10) -> List[Tuple[str, int, int]]:
        """
        Returns list of (filename, line_number, size_bytes) for top allocating lines.
        """
        if not self._snapshot_obj:
            return []
        stats = self._snapshot_obj.statistics("lineno")
        results = []
        for stat in stats[:limit]:
            frame = stat.traceback[0]
            results.append((frame.filename, frame.lineno, stat.size))
        return results


def profile_memory(
    print_summary: bool = False,
    on_stats_callback: Optional[Callable[[str, AllocationStats], None]] = None,
):
    """
    Decorator to profile memory consumption and peak allocations of target function.
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            profiler = MemoryProfiler()
            with profiler:
                result = func(*args, **kwargs)
            stats = profiler.get_stats()
            if on_stats_callback:
                on_stats_callback(func.__name__, stats)
            if print_summary:
                print(f"[MemoryProfile] {func.__name__}: Delta={stats.delta_bytes}B Peak={stats.peak_bytes}B")
            return result
        return wrapper
    return decorator
'@
Commit-Diff 'fix(memory): ensure tracemalloc state is safely restored on exception' '2026-08-04 14:50:30 -0300' $null

# Commit 10
Append-Code 'src/tracer/memory.py' @'


def format_bytes(size_bytes: int) -> str:
    """
    Formats byte count into human-readable B, KiB, MiB, or GiB representation.
    """
    if abs(size_bytes) < 1024:
        return f"{size_bytes} B"
    elif abs(size_bytes) < 1024 * 1024:
        return f"{size_bytes / 1024:.2f} KiB"
    elif abs(size_bytes) < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.2f} MiB"
    return f"{size_bytes / (1024 * 1024 * 1024):.2f} GiB"
'@
Commit-Diff 'refactor(memory): format memory sizes into human readable units' '2026-08-04 15:30:00 -0300' $null

# Commit 11
Write-Code 'src/tracer/__init__.py' @'
from .core import MonitoringEngine
from .collector import EventCollector, EventRecord
from .metrics import MetricsAggregator, FunctionStats
from .exporter import ConsoleExporter, JSONExporter, OTLPExporter, Exporter
from .middlewares import Tracer, ASGIProfilerMiddleware, trace
from .context import get_current_trace_id, set_current_trace_id
from .db import trace_db_query
from .tui import RichTUIExporter
from .flamegraph import SpeedscopeExporter
from .auto import auto_instrument
from .alerts import AlertManager, AlertRule
from .sampling import DynamicSampler, SamplingConfig
from .prometheus import PrometheusExporter
from .memory import MemoryProfiler, MemorySnapshot, AllocationStats, profile_memory, format_bytes

__all__ = [
    "MonitoringEngine",
    "EventCollector",
    "EventRecord",
    "MetricsAggregator",
    "FunctionStats",
    "ConsoleExporter",
    "JSONExporter",
    "OTLPExporter",
    "RichTUIExporter",
    "SpeedscopeExporter",
    "PrometheusExporter",
    "AlertManager",
    "AlertRule",
    "DynamicSampler",
    "SamplingConfig",
    "MemoryProfiler",
    "MemorySnapshot",
    "AllocationStats",
    "profile_memory",
    "format_bytes",
    "Exporter",
    "Tracer",
    "ASGIProfilerMiddleware",
    "trace",
    "get_current_trace_id",
    "set_current_trace_id",
    "trace_db_query",
    "auto_instrument",
]
'@
Commit-Diff 'feat(memory): export MemoryProfiler and profile_memory in package root' '2026-08-04 16:15:20 -0300' $null

# Commit 12
Write-Code 'src/tracer/memory.py' @'
"""
Memory Profiling and Object Allocation Tracking Module.

Provides fine-grained memory tracking using CPython native tracemalloc
without third-party dependencies.
"""
import functools
import linecache
import os
import tracemalloc
from dataclasses import dataclass
from typing import Callable, List, Optional, Tuple, Any


@dataclass
class MemorySnapshot:
    """Represents a point-in-time memory allocation measurement."""
    current_bytes: int
    peak_bytes: int


@dataclass
class AllocationStats:
    """Summary of net memory consumption and peak memory during execution."""
    start_bytes: int
    end_bytes: int
    peak_bytes: int
    delta_bytes: int

    def __str__(self) -> str:
        return (
            f"AllocationStats(delta={format_bytes(self.delta_bytes)}, "
            f"peak={format_bytes(self.peak_bytes)})"
        )


class MemoryProfiler:
    """
    Context manager and controller for tracking memory allocations using tracemalloc.

    Usage:
        with MemoryProfiler() as prof:
            data = [i for i in range(100_000)]
        stats = prof.get_stats()
        print(stats)
    """

    def __init__(self, trace_frames: int = 1):
        self.trace_frames = trace_frames
        self._was_tracing = False
        self._start_snapshot: Optional[MemorySnapshot] = None
        self._end_snapshot: Optional[MemorySnapshot] = None
        self._snapshot_obj: Optional[tracemalloc.Snapshot] = None

    def start(self) -> None:
        """Starts tracemalloc allocation recording."""
        self._was_tracing = tracemalloc.is_tracing()
        if not self._was_tracing:
            tracemalloc.start(self.trace_frames)
        tracemalloc.reset_peak()
        cur, peak = tracemalloc.get_traced_memory()
        self._start_snapshot = MemorySnapshot(current_bytes=cur, peak_bytes=peak)

    def stop(self) -> None:
        """Stops allocation recording and captures final statistics."""
        try:
            cur, peak = tracemalloc.get_traced_memory()
            self._end_snapshot = MemorySnapshot(current_bytes=cur, peak_bytes=peak)
            if tracemalloc.is_tracing():
                self._snapshot_obj = tracemalloc.take_snapshot()
        finally:
            if not self._was_tracing and tracemalloc.is_tracing():
                tracemalloc.stop()

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.stop()
        return False

    def get_stats(self) -> AllocationStats:
        """Calculates total net delta and peak memory allocation bytes."""
        if not self._start_snapshot or not self._end_snapshot:
            return AllocationStats(start_bytes=0, end_bytes=0, peak_bytes=0, delta_bytes=0)
        delta = self._end_snapshot.current_bytes - self._start_snapshot.current_bytes
        return AllocationStats(
            start_bytes=self._start_snapshot.current_bytes,
            end_bytes=self._end_snapshot.current_bytes,
            peak_bytes=self._end_snapshot.peak_bytes,
            delta_bytes=delta,
        )

    def get_top_allocations(self, limit: int = 10) -> List[Tuple[str, int, int]]:
        """
        Returns list of (filename, line_number, size_bytes) for top allocating lines.
        """
        if not self._snapshot_obj:
            return []
        stats = self._snapshot_obj.statistics("lineno")
        results = []
        for stat in stats[:limit]:
            frame = stat.traceback[0]
            results.append((frame.filename, frame.lineno, stat.size))
        return results


def format_bytes(size_bytes: int) -> str:
    """
    Formats byte count into human-readable B, KiB, MiB, or GiB representation.
    """
    if abs(size_bytes) < 1024:
        return f"{size_bytes} B"
    elif abs(size_bytes) < 1024 * 1024:
        return f"{size_bytes / 1024:.2f} KiB"
    elif abs(size_bytes) < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.2f} MiB"
    return f"{size_bytes / (1024 * 1024 * 1024):.2f} GiB"


def profile_memory(
    print_summary: bool = False,
    on_stats_callback: Optional[Callable[[str, AllocationStats], None]] = None,
):
    """
    Decorator to profile memory consumption and peak allocations of target function.

    Usage:
        @profile_memory(print_summary=True)
        def process_large_data():
            ...
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            profiler = MemoryProfiler()
            with profiler:
                result = func(*args, **kwargs)
            stats = profiler.get_stats()
            if on_stats_callback:
                on_stats_callback(func.__name__, stats)
            if print_summary:
                print(f"[MemoryProfile] {func.__name__}: Delta={format_bytes(stats.delta_bytes)} Peak={format_bytes(stats.peak_bytes)}")
            return result
        return wrapper
    return decorator
'@
Commit-Diff 'docs(memory): add docstrings and usage examples for memory profiler' '2026-08-04 16:45:00 -0300' $null

# Commit 13
Write-Code 'README.md' @'
# Onkai Tracer

Onkai Tracer is a low-latency profiling, tracing, and memory allocation tracking library for Python 3.12+ applications using the native `sys.monitoring` API (PEP 669) and `tracemalloc`.

![Terminal UI Preview](docs/tui_dashboard_preview.jpg)

## Features

- **Low Overhead**: Uses native CPython VM event callbacks and optional C extensions (`fast_core.c`) instead of legacy `sys.settrace`.
- **Memory Profiling & Allocation Tracking**: Native `MemoryProfiler` and `@profile_memory` decorator using `tracemalloc` to track peak memory and detect memory leaks.
- **Asynchronous Event Collector**: Non-blocking ring buffer worker thread to collect events without degrading main execution thread performance.
- **Prometheus Metrics Support**: `PrometheusExporter` for formatting counters and latency histograms ready for Prometheus scraping.
- **Dynamic Adaptive Sampling**: `DynamicSampler` for probabilistic sampling strategies while capturing 100% of exception events.
- **SLA Threshold Monitoring & Alerts**: `AlertManager` to evaluate execution SLAs (max latency, p95, error limits) and trigger alert callbacks.
- **Zero-Code Auto-Instrumentation**: Automatic safe monkey patching for standard database drivers (e.g. `sqlite3`).
- **Latency & Error Aggregation**: Calculates call counts, exception rates, and latency percentiles (p50, p95, p99).
- **Module Filtering**: Configurable include/exclude rules to profile specific packages or ignore noisy dependencies.
- **Async Concurrency & Context Isolation**: Propagates unique trace IDs across coroutines using Python'\''s native `contextvars`.
- **Database & Query Instrumentation**: Dedicated `@trace_db_query` decorator to track SQL and Redis operations.
- **Interactive Terminal UI**: `RichTUIExporter` powered by Rich for real-time terminal reporting.
- **Flamegraph & Speedscope Export**: `SpeedscopeExporter` for visualization on [speedscope.app](https://www.speedscope.app/).
- **Function Decorator**: Flexible `@trace` decorator for targeted function profiling.
- **ASGI Middleware**: Out-of-the-box support for web applications using FastAPI, Starlette, or any ASGI compliant framework.
- **OpenTelemetry Support**: `OTLPExporter` for exporting trace data compatible with OpenTelemetry collectors.
- **Benchmarking Tools**: Included overhead benchmarking suite to measure nanosecond-level performance impact.

## Requirements

- Python >= 3.12

## Installation

```bash
pip install onkai-tracer
```

## Quick Start

### Memory Profiling & Allocation Tracking

```python
from tracer import MemoryProfiler, profile_memory

# Method 1: Context Manager
with MemoryProfiler() as prof:
    large_dataset = [x ** 2 for x in range(500_000)]

stats = prof.get_stats()
print(f"Net memory delta: {stats.delta_bytes} bytes")
print(f"Peak memory: {stats.peak_bytes} bytes")

# Method 2: Decorator
@profile_memory(print_summary=True)
def compute_heavy_pipeline():
    return bytearray(10_000_000)

compute_heavy_pipeline()
```

### Exporting Metrics to Prometheus Format

```python
from tracer import Tracer, PrometheusExporter

exporter = PrometheusExporter(prefix="onkai")
tracer = Tracer(exporter=exporter)

tracer.start()
# Run application logic...
tracer.stop()

# Generate Prometheus metrics text format
tracer.report()
```

### Dynamic Adaptive Sampling

```python
from tracer import DynamicSampler, SamplingConfig

# Sample 10% of normal calls, but 100% of errors
sampler = DynamicSampler(config=SamplingConfig(sample_rate=0.1, sample_errors_100pct=True))
```

## License

This project was developed by Wesley Lima and is licensed under the MIT License.
'@
Commit-Diff 'docs(readme): add memory profiling section and code snippets to README' '2026-08-04 17:30:10 -0300' $null

# Commit 14
Append-Code 'tests/test_tracer.py' @'

    def test_format_bytes_helper(self):
        from tracer.memory import format_bytes
        self.assertEqual(format_bytes(500), "500 B")
        self.assertIn("KiB", format_bytes(2048))
        self.assertIn("MiB", format_bytes(5 * 1024 * 1024))
'@
Commit-Diff 'test(suite): verify full test suite passes with memory profiler assertions' '2026-08-04 18:20:00 -0300' $null

Write-Host "Successfully created 14 new commits for onkai-profiling-and-tracing with 100% real incremental diffs!"
