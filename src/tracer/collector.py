import queue
import threading
from dataclasses import dataclass
from typing import Any, Callable, Optional
from .context import get_current_trace_id


@dataclass(slots=True)
class EventRecord:
    event_type: str
    func_name: str
    filename: str
    lineno: int
    timestamp_ns: int
    trace_id: Optional[str] = None
    payload: Optional[Any] = None


class EventCollector:
    """
    Async collector using Lock-free/Thread-safe Queue (Ring Buffer)
    to process sys.monitoring events without blocking main execution threads.
    """

    def __init__(self, maxsize: int = 100000, batch_handler: Optional[Callable[[list[EventRecord]], None]] = None):
        self.queue: queue.Queue = queue.Queue(maxsize=maxsize)
        self.batch_handler = batch_handler
        self._worker_thread: Optional[threading.Thread] = None
        self._running = False

    def push(self, event_type: str, code_obj, timestamp_ns: int, payload: Optional[Any] = None) -> None:
        record = EventRecord(
            event_type=event_type,
            func_name=code_obj.co_qualname if hasattr(code_obj, "co_qualname") else code_obj.co_name,
            filename=code_obj.co_filename,
            lineno=code_obj.co_firstlineno,
            timestamp_ns=timestamp_ns,
            trace_id=get_current_trace_id(),
            payload=payload,
        )
        try:
            self.queue.put_nowait(record)
        except queue.Full:
            try:
                self.queue.get_nowait()
                self.queue.put_nowait(record)
            except (queue.Empty, queue.Full):
                pass

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._worker_thread = threading.Thread(target=self._worker_loop, daemon=True, name="onkai-collector-worker")
        self._worker_thread.start()

    def stop(self) -> None:
        if not self._running:
            return
        self._running = False
        if self._worker_thread:
            self._worker_thread.join(timeout=1.0)

    def _worker_loop(self) -> None:
        batch: list[EventRecord] = []
        while self._running or not self.queue.empty():
            try:
                record = self.queue.get(timeout=0.05)
                batch.append(record)
                if len(batch) >= 1000:
                    self._flush(batch)
            except queue.Empty:
                if batch:
                    self._flush(batch)

        if batch:
            self._flush(batch)

    def _flush(self, batch: list[EventRecord]) -> None:
        if self.batch_handler:
            try:
                self.batch_handler(batch.copy())
            except Exception:
                pass
        batch.clear()
