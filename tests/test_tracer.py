import os
import json
import time
import asyncio
import sqlite3
import unittest
from tracer import (
    Tracer,
    MonitoringEngine,
    OTLPExporter,
    RichTUIExporter,
    SpeedscopeExporter,
    PrometheusExporter,
    AlertManager,
    AlertRule,
    DynamicSampler,
    SamplingConfig,
    trace,
    get_current_trace_id,
    set_current_trace_id,
    trace_db_query,
    auto_instrument,
)


def sample_fast_function():
    return 42


def sample_slow_function():
    time.sleep(0.01)
    return "done"


def sample_exception_function():
    raise ValueError("Erro de teste")


class TestTracer(unittest.TestCase):
    def test_monitoring_engine_start_stop(self):
        engine = MonitoringEngine()
        self.assertFalse(engine.is_active)
        engine.start()
        self.assertTrue(engine.is_active)
        engine.stop()
        self.assertFalse(engine.is_active)

    def test_tracer_captures_execution(self):
        tracer = Tracer()
        tracer.start()

        sample_fast_function()
        sample_slow_function()

        tracer.stop()
        time.sleep(0.1)

        summary = tracer.aggregator.get_summary()

        self.assertIn("sample_fast_function", summary)
        self.assertGreaterEqual(summary["sample_fast_function"]["calls"], 1)
        self.assertIn("sample_slow_function", summary)
        self.assertGreaterEqual(summary["sample_slow_function"]["avg_ms"], 9.0)

    def test_tracer_captures_exceptions(self):
        tracer = Tracer()
        tracer.start()

        try:
            sample_exception_function()
        except ValueError:
            pass

        tracer.stop()
        time.sleep(0.1)

        summary = tracer.aggregator.get_summary()

        self.assertIn("sample_exception_function", summary)
        self.assertGreaterEqual(summary["sample_exception_function"]["errors"], 1)

    def test_tracer_custom_module_filtering(self):
        tracer = Tracer(include_modules=["test_tracer.py"])
        tracer.start()

        sample_fast_function()

        tracer.stop()
        time.sleep(0.1)

        summary = tracer.aggregator.get_summary()
        self.assertIn("sample_fast_function", summary)

    def test_trace_decorator(self):
        @trace
        def decorated_function():
            return "decorated"

        res = decorated_function()
        self.assertEqual(res, "decorated")

    def test_otlp_exporter(self):
        test_file = "test_otlp_spans.json"
        if os.path.exists(test_file):
            os.remove(test_file)

        exporter = OTLPExporter(service_name="test-service", filepath=test_file)
        tracer = Tracer(exporter=exporter)

        tracer.start()
        sample_fast_function()
        tracer.stop()
        time.sleep(0.1)
        tracer.report()

        self.assertTrue(os.path.exists(test_file))
        with open(test_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        self.assertIn("resourceSpans", data)
        self.assertEqual(
            data["resourceSpans"][0]["resource"]["attributes"][0]["value"]["stringValue"],
            "test-service",
        )

        if os.path.exists(test_file):
            os.remove(test_file)

    def test_async_context_propagation(self):
        async def async_task(name: str, expected_id: str):
            set_current_trace_id(expected_id)
            await asyncio.sleep(0.01)
            self.assertEqual(get_current_trace_id(), expected_id)

        async def main():
            await asyncio.gather(
                async_task("task1", "trace-id-1"),
                async_task("task2", "trace-id-2"),
            )

        asyncio.run(main())

    def test_trace_db_query_decorator(self):
        tracer = Tracer()
        tracer.start()

        @trace_db_query(collector=tracer.collector)
        def fetch_user_by_id(user_id: int):
            time.sleep(0.005)
            return {"id": user_id, "name": "Alice"}

        user = fetch_user_by_id(1)
        self.assertEqual(user["name"], "Alice")

        tracer.stop()
        time.sleep(0.1)

        summary = tracer.aggregator.get_summary()
        self.assertIn("db_query:fetch_user_by_id", summary)
        self.assertGreaterEqual(summary["db_query:fetch_user_by_id"]["calls"], 1)

    def test_rich_tui_exporter(self):
        exporter = RichTUIExporter()
        tracer = Tracer(exporter=exporter)
        tracer.start()
        sample_fast_function()
        tracer.stop()
        time.sleep(0.1)
        tracer.report()

    def test_speedscope_exporter(self):
        test_file = "test_speedscope.json"
        if os.path.exists(test_file):
            os.remove(test_file)

        exporter = SpeedscopeExporter(filepath=test_file)
        tracer = Tracer(exporter=exporter)

        tracer.start()
        sample_fast_function()
        tracer.stop()
        time.sleep(0.1)
        tracer.report()

        self.assertTrue(os.path.exists(test_file))
        with open(test_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        self.assertIn("profiles", data)
        self.assertEqual(data["exporter"], "onkai-tracer@0.1.0")

        if os.path.exists(test_file):
            os.remove(test_file)

    def test_auto_instrumentation(self):
        tracer = Tracer()
        auto_instrument(collector=tracer.collector)
        tracer.start()

        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE users (id INT, name TEXT);")

        tracer.stop()
        time.sleep(0.1)

        summary = tracer.aggregator.get_summary()
        self.assertTrue(any("auto:sqlite3" in k for k in summary.keys()))

    def test_alert_manager(self):
        rule = AlertRule(function_name="sample_slow_function", max_avg_ms=1.0)
        alerts_received = []

        def callback(func_name, metric, data):
            alerts_received.append((func_name, metric))

        manager = AlertManager(rules=[rule], on_alert_callback=callback)

        tracer = Tracer()
        tracer.start()
        sample_slow_function()
        tracer.stop()
        time.sleep(0.1)

        summary = tracer.aggregator.get_summary()
        alerts = manager.check_thresholds(summary)

        self.assertGreaterEqual(len(alerts), 1)
        self.assertEqual(len(alerts_received), 1)

    def test_dynamic_sampler(self):
        sampler = DynamicSampler(config=SamplingConfig(sample_rate=0.0, sample_errors_100pct=True))
        self.assertFalse(sampler.should_sample(is_error=False))
        self.assertTrue(sampler.should_sample(is_error=True))

    def test_prometheus_exporter(self):
        exporter = PrometheusExporter()
        tracer = Tracer(exporter=exporter)
        tracer.start()
        sample_fast_function()
        tracer.stop()
        time.sleep(0.1)
        summary = tracer.aggregator.get_summary()
        metrics_text = exporter.generate_metrics_text(summary)
        self.assertIn("onkai_function_calls_total", metrics_text)


if __name__ == "__main__":
    unittest.main()

    def test_memory_profiler_allocation_delta(self):
        from tracer.memory import MemoryProfiler
        with MemoryProfiler() as prof:
            data = [b"x" * 1024 for _ in range(100)]
        stats = prof.get_stats()
        self.assertGreaterEqual(stats.peak_bytes, 102400)

    def test_memory_top_allocations(self):
        from tracer.memory import MemoryProfiler
        with MemoryProfiler(trace_frames=1) as prof:
            allocated_block = bytearray(50000)
        top = prof.get_top_allocations(limit=5)
        self.assertIsInstance(top, list)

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

    def test_format_bytes_helper(self):
        from tracer.memory import format_bytes
        self.assertEqual(format_bytes(500), "500 B")
        self.assertIn("KiB", format_bytes(2048))
        self.assertIn("MiB", format_bytes(5 * 1024 * 1024))

    def test_flight_recorder_capacity_rollover(self):
        from tracer.flight_recorder import FlightRecorder
        rec = FlightRecorder(capacity=5)
        for i in range(10):
            rec.record(f"func_{i}", "START")
        self.assertEqual(rec.size(), 5)

    def test_flight_recorder_event_retention(self):
        from tracer.flight_recorder import FlightRecorder
        rec = FlightRecorder(capacity=10)
        rec.record("alpha", "START", extra_info="test_info")
        rec.record("alpha", "RETURN", duration_ns=5000)
        self.assertEqual(rec.size(), 2)

    def test_auto_flight_dump_on_exception(self):
        from tracer.flight_recorder import FlightRecorder, AutoFlightDumpContext
        rec = FlightRecorder(capacity=10)
        try:
            with AutoFlightDumpContext(rec):
                rec.record("step_1", "START")
                raise RuntimeError("Fault injection")
        except RuntimeError:
            pass

        summary = rec.dump_summary()
        self.assertTrue(any(e["event_type"] == "EXCEPTION" for e in summary.events))

    def test_call_graph_aggregator(self):
        from tracer.graph import CallGraphAggregator
        graph = CallGraphAggregator()
        graph.add_call("main", "service_call", duration_ns=10000)
        graph.add_call("service_call", "db_query", duration_ns=4000)

        self.assertIn("main", graph.nodes)
        self.assertIn("db_query", graph.nodes)
        self.assertEqual(graph.edges[("main", "service_call")].call_count, 1)

    def test_call_graph_export_dot_and_ascii(self):
        from tracer.graph import CallGraphAggregator
        graph = CallGraphAggregator()
        graph.add_call("controller", "service", 1000)
        graph.add_call("service", "repository", 500)

        dot = graph.export_dot()
        self.assertIn("digraph CallGraph", dot)
        self.assertIn('"controller" -> "service"', dot)

        tree = graph.export_ascii_tree("controller")
        self.assertIn("controller", tree)
        self.assertIn("service", tree)
        self.assertIn("repository", tree)

    def test_full_flight_recorder_and_graph_integration(self):
        from tracer import FlightRecorder, CallGraphAggregator
        rec = FlightRecorder()
        graph = CallGraphAggregator()
        rec.record("api_call", "START")
        graph.add_call("api_call", "auth_check", 2000)
        self.assertEqual(rec.size(), 1)
        self.assertEqual(len(graph.nodes), 2)
