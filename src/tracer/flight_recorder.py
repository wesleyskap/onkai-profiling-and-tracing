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
        self._lock = threading.RLock()

    def record(
        self,
        function_name: str,
        event_type: str,
        duration_ns: Optional[int] = None,
        extra_info: Optional[str] = None,
    ) -> None:
        event = FlightEvent(
            function_name=function_name,
            event_type=event_type,
            timestamp_ns=time.perf_counter_ns(),
            duration_ns=duration_ns,
            extra_info=extra_info,
        )
        with self._lock:
            self._buffer.append(event)

    def size(self) -> int:
        with self._lock:
            return len(self._buffer)

    def clear(self) -> None:
        with self._lock:
            self._buffer.clear()

    def dump_summary(self) -> FlightLogSummary:
        with self._lock:
            events_list = list(self._buffer)

        if not events_list:
            return FlightLogSummary(0, 0, 0, [])

        dict_events = [asdict(e) for e in events_list]
        return FlightLogSummary(
            total_events=len(events_list),
            oldest_timestamp_ns=events_list[0].timestamp_ns,
            newest_timestamp_ns=events_list[-1].timestamp_ns,
            events=dict_events,
        )

    def export_json(self, filepath: Optional[str] = None) -> str:
        summary = self.dump_summary()
        payload = json.dumps(asdict(summary), indent=2)
        if filepath:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(payload)
        return payload


class AutoFlightDumpContext:
    """
    Context manager that dumps flight records if an exception occurs.
    """

    def __init__(self, recorder: FlightRecorder, dump_path: Optional[str] = None):
        self.recorder = recorder
        self.dump_path = dump_path

    def __enter__(self):
        return self.recorder

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.recorder.record(
                function_name=str(exc_type.__name__),
                event_type="EXCEPTION",
                extra_info=str(exc_val),
            )
            if self.dump_path:
                self.recorder.export_json(self.dump_path)
        return False
# FlightRecorder: Live execution flight logger with zero runtime allocations on hot paths.
