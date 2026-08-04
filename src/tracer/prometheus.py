from typing import Dict
from .exporter import Exporter


class PrometheusExporter(Exporter):
    """
    Exports metrics formatted for Prometheus scraping endpoint.
    """

    def __init__(self, prefix: str = "onkai"):
        self.prefix = prefix

    def generate_metrics_text(self, summary: Dict[str, dict]) -> str:
        lines = []

        # Function calls total
        lines.append(f"# HELP {self.prefix}_function_calls_total Total number of function calls")
        lines.append(f"# TYPE {self.prefix}_function_calls_total counter")
        for func_name, data in summary.items():
            lines.append(f'{self.prefix}_function_calls_total{{function="{func_name}"}} {data["calls"]}')

        # Function errors total
        lines.append(f"# HELP {self.prefix}_function_errors_total Total number of function errors")
        lines.append(f"# TYPE {self.prefix}_function_errors_total counter")
        for func_name, data in summary.items():
            lines.append(f'{self.prefix}_function_errors_total{{function="{func_name}"}} {data["errors"]}')

        # Function latency p95
        lines.append(f"# HELP {self.prefix}_function_latency_p95_ms p95 latency in milliseconds")
        lines.append(f"# TYPE {self.prefix}_function_latency_p95_ms gauge")
        for func_name, data in summary.items():
            lines.append(f'{self.prefix}_function_latency_p95_ms{{function="{func_name}"}} {data["p95_ms"]}')

        return "\n".join(lines) + "\n"

    def export(self, summary: Dict[str, dict]) -> None:
        text = self.generate_metrics_text(summary)
        print(text)
