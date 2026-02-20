import functools
import time
import uuid
from typing import Callable, Optional, List, Any
from .core import MonitoringEngine
from .collector import EventCollector
from .metrics import MetricsAggregator
from .exporter import ConsoleExporter, Exporter
from .context import set_current_trace_id


class Tracer:
    """
    Main facade for Onkai Tracer.
    """

    def __init__(
        self,
        exporter: Optional[Exporter] = None,
        include_modules: Optional[List[str]] = None,
        exclude_modules: Optional[List[str]] = None,
    ):
        self.aggregator = MetricsAggregator()
        self.collector = EventCollector(batch_handler=self.aggregator.process_events)
        self.engine = MonitoringEngine(
            include_modules=include_modules,
            exclude_modules=exclude_modules,
        )
        self.exporter = exporter or ConsoleExporter()

        self.engine.register_callbacks(
            on_start=lambda code, offset, ts: self.collector.push("START", code, ts),
            on_return=lambda code, offset, val, ts: self.collector.push("RETURN", code, ts),
            on_unwind=lambda code, offset, exc, ts: self.collector.push("UNWIND", code, ts),
        )

    def start(self) -> None:
        self.collector.start()
        self.engine.start()

    def stop(self) -> None:
        self.engine.stop()
        self.collector.stop()

    def report(self) -> None:
        summary = self.aggregator.get_summary()
        self.exporter.export(summary)


def trace(func: Optional[Callable] = None, *, tracer: Optional[Tracer] = None):
    """
    Decorator to profile and trace specific functions explicitly.
    """
    def decorator(fn: Callable) -> Callable:
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            t = tracer or Tracer()
            set_current_trace_id(str(uuid.uuid4()))
            t.start()
            try:
                return fn(*args, **kwargs)
            finally:
                t.stop()
                time.sleep(0.05)
                t.report()
        return wrapper

    if func is None:
        return decorator
    return decorator(func)


class ASGIProfilerMiddleware:
    """
    ASGI Middleware to attach Onkai Tracer to frameworks like FastAPI/Starlette
    with async context boundary isolation.
    """

    def __init__(self, app: Callable, tracer: Optional[Tracer] = None):
        self.app = app
        self.tracer = tracer or Tracer()

    async def __call__(self, scope: dict, receive: Callable, send: Callable) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        set_current_trace_id(str(uuid.uuid4()))
        self.tracer.start()
        try:
            await self.app(scope, receive, send)
        finally:
            self.tracer.stop()
            self.tracer.report()
