# Onkai Tracer

Onkai Tracer is a low-latency profiling, tracing, and memory allocation tracking library for Python 3.12+ applications using the native `sys.monitoring` API (PEP 669) and `tracemalloc`.

![Terminal UI Preview](docs/tui_dashboard_preview.jpg)

## Features

- **Low Overhead**: Uses native CPython VM event callbacks and optional C extensions (`fast_core.c`) instead of legacy `sys.settrace`.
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

### Memory Profiling & Allocation Tracking

```python
from tracer import MemoryProfiler, profile_memory

# Method 1: Context Manager
with MemoryProfiler() as prof:
    large_dataset = [x ** 2 for x in range(500_000)]

stats = prof.get_stats()
print(f"Net memory delta: {stats.delta_bytes} bytes")
print(f"Peak memory: {stats.peak_bytes} bytes")

# Method 2: Decorator
@profile_memory(print_summary=True)
def compute_heavy_pipeline():
    return bytearray(10_000_000)

compute_heavy_pipeline()
```

### Exporting Metrics to Prometheus Format

```python
from tracer import Tracer, PrometheusExporter

exporter = PrometheusExporter(prefix="onkai")
tracer = Tracer(exporter=exporter)

tracer.start()
# Run application logic...
tracer.stop()

# Generate Prometheus metrics text format
tracer.report()
```

### Dynamic Adaptive Sampling

```python
from tracer import DynamicSampler, SamplingConfig

# Sample 10% of normal calls, but 100% of errors
sampler = DynamicSampler(config=SamplingConfig(sample_rate=0.1, sample_errors_100pct=True))
```

## License

This project was developed by Wesley Lima and is licensed under the MIT License.
