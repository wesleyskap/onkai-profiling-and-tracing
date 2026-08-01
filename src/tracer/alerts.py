from dataclasses import dataclass
from typing import Callable, Dict, Optional, List


@dataclass
class AlertRule:
    function_name: str
    max_avg_ms: Optional[float] = None
    max_p95_ms: Optional[float] = None
    max_error_count: Optional[int] = None


class AlertManager:
    """
    Monitors metrics thresholds and triggers alerts when SLAs are breached.
    """

    def __init__(
        self,
        rules: Optional[List[AlertRule]] = None,
        on_alert_callback: Optional[Callable[[str, str, dict], None]] = None,
    ):
        self.rules = rules or []
        self.on_alert_callback = on_alert_callback

    def check_thresholds(self, summary: Dict[str, dict]) -> List[str]:
        alerts_triggered: List[str] = []

        for rule in self.rules:
            if rule.function_name in summary:
                data = summary[rule.function_name]

                if rule.max_avg_ms is not None and data.get("avg_ms", 0) > rule.max_avg_ms:
                    msg = f"SLA Breach: {rule.function_name} avg_ms ({data['avg_ms']}) exceeds threshold ({rule.max_avg_ms}ms)"
                    alerts_triggered.append(msg)
                    if self.on_alert_callback:
                        self.on_alert_callback(rule.function_name, "max_avg_ms", data)

                if rule.max_p95_ms is not None and data.get("p95_ms", 0) > rule.max_p95_ms:
                    msg = f"SLA Breach: {rule.function_name} p95_ms ({data['p95_ms']}) exceeds threshold ({rule.max_p95_ms}ms)"
                    alerts_triggered.append(msg)
                    if self.on_alert_callback:
                        self.on_alert_callback(rule.function_name, "max_p95_ms", data)

                if rule.max_error_count is not None and data.get("errors", 0) > rule.max_error_count:
                    msg = f"SLA Breach: {rule.function_name} errors ({data['errors']}) exceeds threshold ({rule.max_error_count})"
                    alerts_triggered.append(msg)
                    if self.on_alert_callback:
                        self.on_alert_callback(rule.function_name, "max_error_count", data)

        return alerts_triggered
