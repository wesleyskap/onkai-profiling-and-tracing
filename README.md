# Onkai Tracer

Onkai Tracer is a low-latency profiling and tracing library for Python 3.12+ applications using the native `sys.monitoring` API (PEP 669).

![Terminal UI Preview](docs/tui_dashboard_preview.jpg)

## Features

- **Low Overhead**: Uses native CPython VM event callbacks and optional C extensions (`fast_core.c`) instead of legacy `sys.settrace`.
- **Asynchronous Event Collector**: Non-blocking ring buffer worker thread to collect events without degrading main execution thread performance.
- **Prometheus Metrics Support**: `PrometheusExporter` for formatting counters and latency histograms ready for Prometheus scraping.
- **Dynamic Adaptive Sampling**: `DynamicSampler` for probabilistic sampling strategies while capturing 100% of exception events.
- **SLA Threshold Monitoring & Alerts**: `AlertManager` to evaluate execution SLAs (max latency, p95, error limits) and trigger alert callbacks.
- **Zero-Code Auto-Instrumentation**: Automatic safe monkey patching for standard database drivers (e.g. `sqlite3`).
- **Latency & Error Aggregation**: Calculates call counts, exception rates, and latency percentiles (p50, p95, p99).
- **Module Filtering**: Configurable include/exclude rules to profile specific packages or ignore noisy dependencies.
- **Async Concurrency & Context Isolation**: Propagates unique trace IDs across coroutines using Python's native `contextvars`.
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

if sampler.should_sample(is_error=False):
    pass # Process trace event
```

### SLA Monitoring & Alerts

```python
from tracer import Tracer, AlertManager, AlertRule

rules = [
    AlertRule(function_name="process_payment", max_p95_ms=100.0, max_error_count=0)
]

def handle_alert(func_name, metric, data):
    print(f"ALERT! SLA breach on {func_name} for {metric}: {data}")

alert_mgr = AlertManager(rules=rules, on_alert_callback=handle_alert)

tracer = Tracer()
tracer.start()
# Execute application logic...
tracer.stop()

summary = tracer.aggregator.get_summary()
alert_mgr.check_thresholds(summary)
```

### Zero-Code Auto-Instrumentation

```python
import sqlite3
from tracer import Tracer, auto_instrument

tracer = Tracer()
auto_instrument(collector=tracer.collector)

tracer.start()

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE users (id INT, name TEXT);")

tracer.stop()
tracer.report()
```

### Flamegraph / Speedscope Visualization

```python
from tracer import Tracer, SpeedscopeExporter

exporter = SpeedscopeExporter(filepath="speedscope_profile.json")
tracer = Tracer(exporter=exporter)

tracer.start()
# Run application logic...
tracer.stop()
tracer.report()
```

Import `speedscope_profile.json` into [https://www.speedscope.app/](https://www.speedscope.app/) for visual stack traces and flamegraphs.

### Real-Time Terminal UI (Rich)

```python
from tracer import Tracer, RichTUIExporter

tracer = Tracer(exporter=RichTUIExporter())
tracer.start()

# Run application logic...

tracer.stop()
tracer.report()
```

### Standard Tracing

```python
import time
from tracer import Tracer

def process_data():
    time.sleep(0.02)
    return "completed"

if __name__ == "__main__":
    tracer = Tracer(include_modules=["my_app"])
    tracer.start()

    process_data()

    tracer.stop()
    tracer.report()
```

### Database & Custom Query Tracing

```python
from tracer import Tracer, trace_db_query

tracer = Tracer()
tracer.start()

@trace_db_query(collector=tracer.collector)
def execute_sql_query(query: str):
    # Perform database query
    return [{"id": 1, "name": "item"}]

execute_sql_query("SELECT * FROM items;")
```

### Async / Coroutine Context Tracing

```python
import asyncio
from tracer import set_current_trace_id, get_current_trace_id

async def handle_request(req_id: str):
    set_current_trace_id(req_id)
    await asyncio.sleep(0.01)
    print(f"Executing request in context: {get_current_trace_id()}")

asyncio.run(handle_request("req-123"))
```

### Running Overhead Benchmarks

```bash
python benchmarks/bench_overhead.py
```

### Exporting to OpenTelemetry (OTLP JSON)

```python
from tracer import Tracer, OTLPExporter

exporter = OTLPExporter(service_name="payment-service", filepath="otlp_spans.json")
tracer = Tracer(exporter=exporter)

tracer.start()
# Execute functions or request handlers...
tracer.stop()
tracer.report()
```

### Using the @trace Decorator

```python
from tracer import trace

@trace
def calculate_metrics():
    return sum(range(10000))

calculate_metrics()
```

### FastAPI / ASGI Integration

```python
from fastapi import FastAPI
from tracer import ASGIProfilerMiddleware

app = FastAPI()
app.add_middleware(ASGIProfilerMiddleware)

@app.get("/")
def read_root():
    return {"status": "ok"}
```

## Architecture

1. **MonitoringEngine (`src/tracer/core.py`)**: Subscribes to Python 3.12 VM events (`PY_START`, `PY_RETURN`, `PY_UNWIND`) with native C callback acceleration (`src/tracer/fast_core.c`).
2. **EventCollector (`src/tracer/collector.py`)**: High-throughput queue to buffer trace records asynchronously with context propagation.
3. **DynamicSampler (`src/tracer/sampling.py`)**: Probabilistic adaptive sampling engine for zero-overhead telemetry in high-throughput applications.
4. **Prometheus Metrics (`src/tracer/prometheus.py`)**: Prometheus exporter generating text metrics (counters and gauges).
5. **AlertManager (`src/tracer/alerts.py`)**: Rule engine for SLA verification and callback triggering.
6. **Auto-Instrumentation (`src/tracer/auto.py`)**: Safe monkey-patching for database drivers (`sqlite3`).
7. **Async Context (`src/tracer/context.py`)**: Isolated context variables (`ContextVar`) to map coroutines and concurrent tasks to trace IDs.
8. **Database Instrumentation (`src/tracer/db.py`)**: Custom query tracer for database/storage operations.
9. **Flamegraph Exporter (`src/tracer/flamegraph.py`)**: Speedscope JSON schema exporter for visual call stack profiling.
10. **Terminal UI (`src/tracer/tui.py`)**: Rich-based terminal UI rendering for live latency tables.
11. **MetricsAggregator (`src/tracer/metrics.py`)**: Computes execution durations and percentiles per function.
12. **Exporters (`src/tracer/exporter.py`)**: Support for Console, JSON file, and OpenTelemetry OTLP JSON schema exports.

## License

This project is licensed under the MIT License - see the LICENSE file for details.
