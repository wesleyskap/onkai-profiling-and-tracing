import json
from typing import Dict, List, Any


class Exporter:
    def export(self, summary: Dict[str, dict]) -> None:
        raise NotImplementedError


class ConsoleExporter(Exporter):
    """
    Exports formatted performance reports directly to stdout.
    """

    def export(self, summary: Dict[str, dict]) -> None:
        print("\n" + "=" * 80)
        print(f"{'ONKAI TRACER - PERFORMANCE AND LATENCY REPORT':^80}")
        print("=" * 80)
        print(f"{'Function':<30} | {'Calls':<8} | {'Errors':<6} | {'Avg (ms)':<10} | {'p95 (ms)':<10}")
        print("-" * 80)
        for func_name, data in summary.items():
            print(
                f"{func_name:<30} | {data['calls']:<8} | {data['errors']:<6} | {data['avg_ms']:<10} | {data['p95_ms']:<10}"
            )
        print("=" * 80 + "\n")


class JSONExporter(Exporter):
    """
    Exports performance reports in JSON format to a file.
    """

    def __init__(self, filepath: str = "tracer_report.json"):
        self.filepath = filepath

    def export(self, summary: Dict[str, dict]) -> None:
        with open(self.filepath, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)


class OTLPExporter(Exporter):
    """
    Exports performance summary into OpenTelemetry (OTLP) JSON format schema.
    """

    def __init__(self, service_name: str = "onkai-service", filepath: str = "otlp_spans.json"):
        self.service_name = service_name
        self.filepath = filepath

    def export(self, summary: Dict[str, dict]) -> None:
        resource_spans: List[Dict[str, Any]] = []

        spans: List[Dict[str, Any]] = []
        for func_name, data in summary.items():
            spans.append(
                {
                    "name": func_name,
                    "kind": 1,  # INTERNAL
                    "attributes": [
                        {"key": "calls", "value": {"intValue": data["calls"]}},
                        {"key": "errors", "value": {"intValue": data["errors"]}},
                        {"key": "latency.avg_ms", "value": {"doubleValue": data["avg_ms"]}},
                        {"key": "latency.p95_ms", "value": {"doubleValue": data["p95_ms"]}},
                        {"key": "latency.p99_ms", "value": {"doubleValue": data["p99_ms"]}},
                    ],
                }
            )

        otlp_payload = {
            "resourceSpans": [
                {
                    "resource": {
                        "attributes": [
                            {"key": "service.name", "value": {"stringValue": self.service_name}}
                        ]
                    },
                    "scopeSpans": [
                        {
                            "scope": {"name": "onkai-tracer", "version": "0.1.0"},
                            "spans": spans,
                        }
                    ],
                }
            ]
        }

        with open(self.filepath, "w", encoding="utf-8") as f:
            json.dump(otlp_payload, f, indent=2)
