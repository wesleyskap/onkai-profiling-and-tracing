import time
from tracer import Tracer


def baseline_function():
    """Simple computation function for benchmarking."""
    total = 0
    for i in range(100):
        total += i
    return total


def run_benchmark(iterations: int = 100_000):
    print(f"Running overhead benchmark with {iterations:,} function iterations...\n")

    # 1. Baseline measurement (without Tracer)
    start_ns = time.perf_counter_ns()
    for _ in range(iterations):
        baseline_function()
    end_ns = time.perf_counter_ns()
    baseline_total_ms = (end_ns - start_ns) / 1_000_000
    baseline_avg_ns = (end_ns - start_ns) / iterations

    # 2. Measured run (with Onkai Tracer active)
    tracer = Tracer(include_modules=["bench_overhead.py"])
    tracer.start()

    start_ns = time.perf_counter_ns()
    for _ in range(iterations):
        baseline_function()
    end_ns = time.perf_counter_ns()

    tracer.stop()
    time.sleep(0.1)

    traced_total_ms = (end_ns - start_ns) / 1_000_000
    traced_avg_ns = (end_ns - start_ns) / iterations

    overhead_ns = traced_avg_ns - baseline_avg_ns
    overhead_pct = ((traced_avg_ns - baseline_avg_ns) / baseline_avg_ns) * 100

    print("=" * 70)
    print(f"{'ONKAI TRACER - OVERHEAD BENCHMARK RESULTS':^70}")
    print("=" * 70)
    print(f"Baseline Total Time: {baseline_total_ms:.2f} ms")
    print(f"Baseline Avg / Call:  {baseline_avg_ns:.2f} ns")
    print("-" * 70)
    print(f"Traced Total Time:   {traced_total_ms:.2f} ms")
    print(f"Traced Avg / Call:    {traced_avg_ns:.2f} ns")
    print("-" * 70)
    print(f"Added Overhead / Call: {overhead_ns:.2f} ns ({overhead_pct:.2f}%)")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    run_benchmark(iterations=50_000)
