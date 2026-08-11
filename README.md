# Onkai Tracer

Onkai Tracer is a low-latency profiling, tracing, call graph visualizer, and memory allocation tracking library for Python 3.12+ applications using the native `sys.monitoring` API (PEP 669) and `tracemalloc`.

![Terminal UI Preview](docs/tui_dashboard_preview.jpg)

## Features

- **Low Overhead**: Uses native CPython VM event callbacks and optional C extensions (`fast_core.c`) instead of legacy `sys.settrace`.
- **Live Flight Recorder**: Continuous in-memory ring buffer (`FlightRecorder`) capturing real-time telemetry with automatic diagnostic JSON export on unhandled exceptions (`AutoFlightDumpContext`).
- **Call Graph & Visual Trees**: Hierarchical execution tree (`CallGraphAggregator`) exporting to ASCII trees and Graphviz DOT formats.
- **Memory Profiling & Allocation Tracking**: Native `MemoryProfiler` and `@profile_memory` decorator using `tracemalloc` to track peak memory and detect memory leaks.
- **Asynchronous Event Collector**: Non-blocking ring buffer worker thread to collect events without degrading main execution thread performance.
- **Prometheus Metrics Support**: `PrometheusExporter` for formatting counters and latency histograms ready for Prometheus scraping.
- **Dynamic Adaptive Sampling**: `DynamicSampler` for probabilistic sampling strategies while capturing 100% of exception events.
- **SLA Threshold Monitoring & Alerts**: `AlertManager` to evaluate execution SLAs (max latency, p95, error limits) and trigger alert callbacks.
- **Zero-Code Auto-Instrumentation**: Automatic safe monkey patching for standard database drivers (e.g. `sqlite3`).
- **Latency & Error Aggregation**: Calculates call counts, exception rates, and latency percentiles (p50, p95, p99).
- **Module Filtering**: Configurable include/exclude rules to profile specific packages or ignore noisy dependencies.
- **Async Concurrency & Context Isolation**: Propagates unique trace IDs across coroutines using Python'\''s native `contextvars`.
- **Database & Query Instrumentation**: Dedicated `@trace_db_query` decorator to track SQL and Redis operations.
- **Interactive Terminal UI**: `RichTUIExporter` powered by Rich for real-time terminal reporting.
- **Flamegraph & Speedscope Export**: `SpeedscopeExporter` for visualization on [speedscope.app](https://www.speedscope.app/).
- **Function Decorator**: Flexible `@trace` decorator for targeted function profiling.
- **ASGI Middleware**: Out-of-the-box support for web applications using FastAPI, Starlette, or any ASGI compliant framework.
- **OpenTelemetry Support**: `OTLPExporter` for exporting trace data compatible with OpenTelemetry collectors.
- **Benchmarking Tools**: Included overhead benchmarking suite to measure nanosecond-level performance impact.

## Requirements

- Python >= 3.12

## Installation

```bash
pip install onkai-tracer
```

## Quick Start

### Live Flight Recorder (Circular Trace Buffer)

```python
from tracer import FlightRecorder, AutoFlightDumpContext

recorder = FlightRecorder(capacity=1000)

with AutoFlightDumpContext(recorder, dump_path="crash_report.json"):
    # Critical workload...
    recorder.record("process_order", "START")
```

### Call Graph & ASCII Visual Tree

```python
from tracer import CallGraphAggregator

graph = CallGraphAggregator()
graph.add_call("main", "fetch_data", duration_ns=15000)
graph.add_call("fetch_data", "db_query", duration_ns=8000)

# Print ASCII execution hierarchy
print(graph.export_ascii_tree("main"))

# Export Graphviz DOT graph
dot_code = graph.export_dot()
```

### Memory Profiling & Allocation Tracking

```python
from tracer import MemoryProfiler, profile_memory

with MemoryProfiler() as prof:
    large_dataset = [x ** 2 for x in range(500_000)]

stats = prof.get_stats()
print(f"Net delta: {stats.delta_bytes} bytes, Peak: {stats.peak_bytes} bytes")
```

## License

This project was developed by Wesley Lima and is licensed under the MIT License.
