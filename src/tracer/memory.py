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
