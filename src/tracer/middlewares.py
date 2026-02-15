import functools
import time
from typing import Callable, Optional
from .core import MonitoringEngine
from .collector import EventCollector
from .metrics import MetricsAggregator
from .exporter import ConsoleExporter, Exporter


class Tracer:
    """
    Fachada principal da biblioteca Onkai Tracer.
    """

    def __init__(self, exporter: Optional[Exporter] = None):
        self.aggregator = MetricsAggregator()
        self.collector = EventCollector(batch_handler=self.aggregator.process_events)
        self.engine = MonitoringEngine()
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


class ASGIProfilerMiddleware:
    """
    Middleware ASGI para conectar o Onkai Tracer a frameworks como FastAPI/Starlette.
    """

    def __init__(self, app: Callable, tracer: Optional[Tracer] = None):
        self.app = app
        self.tracer = tracer or Tracer()

    async def __call__(self, scope: dict, receive: Callable, send: Callable) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        self.tracer.start()
        try:
            await self.app(scope, receive, send)
        finally:
            self.tracer.stop()
            self.tracer.report()
