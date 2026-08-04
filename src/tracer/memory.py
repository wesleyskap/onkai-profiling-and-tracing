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
