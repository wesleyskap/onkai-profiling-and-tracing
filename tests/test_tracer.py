import time
import unittest
from tracer import Tracer, MonitoringEngine, trace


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


if __name__ == "__main__":
    unittest.main()
