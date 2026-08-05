import json
import threading
import time
from collections import deque
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional


@dataclass
class FlightEvent:
    function_name: str
    event_type: str  # "START", "RETURN", "EXCEPTION"
    timestamp_ns: int
    duration_ns: Optional[int] = None
    extra_info: Optional[str] = None


@dataclass
class FlightLogSummary:
    total_events: int
    oldest_timestamp_ns: int
    newest_timestamp_ns: int
    events: List[Dict[str, Any]]


class FlightRecorder:
    """
    In-memory bounded ring buffer recording high-resolution execution events.
    """

    def __init__(self, capacity: int = 1000):
        self.capacity = capacity
        self._buffer: deque = deque(maxlen=capacity)
        self._lock = threading.Lock()
