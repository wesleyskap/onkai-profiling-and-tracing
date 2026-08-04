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
