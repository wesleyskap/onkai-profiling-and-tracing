import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class FunctionStats:
    func_name: str
    filename: str
    call_count: int = 0
    error_count: int = 0
    total_time_ns: int = 0
    min_time_ns: int = 0
    max_time_ns: int = 0
    durations_ns: List[int] = field(default_factory=list)

    def add_duration(self, duration_ns: int, has_error: bool = False) -> None:
        self.call_count += 1
        if has_error:
            self.error_count += 1

        self.total_time_ns += duration_ns

        if self.min_time_ns == 0 or duration_ns < self.min_time_ns:
            self.min_time_ns = duration_ns

        if duration_ns > self.max_time_ns:
            self.max_time_ns = duration_ns

        # Guarda amostra para percentis (limite de 10.000 amostras por função para não estourar RAM)
        if len(self.durations_ns) < 10000:
            self.durations_ns.append(duration_ns)

    @property
    def avg_time_ms(self) -> float:
        if self.call_count == 0:
            return 0.0
        return (self.total_time_ns / self.call_count) / 1_000_000

    def percentile_ms(self, p: float) -> float:
        if not self.durations_ns:
            return 0.0
        sorted_d = sorted(self.durations_ns)
        idx = math.ceil((p / 100.0) * len(sorted_d)) - 1
        idx = max(0, min(idx, len(sorted_d) - 1))
        return sorted_d[idx] / 1_000_000


class MetricsAggregator:
    """
    Agrega estatísticas de duração e exceções por função/arquivo.
    """

    def __init__(self):
        self.stats: Dict[str, FunctionStats] = {}
        self._active_starts: Dict[tuple[str, str], List[int]] = {}

    def process_events(self, events) -> None:
        for ev in events:
            key = (ev.func_name, ev.filename)

            if ev.event_type == "START":
                if key not in self._active_starts:
                    self._active_starts[key] = []
                self._active_starts[key].append(ev.timestamp_ns)

            elif ev.event_type in ("RETURN", "UNWIND"):
                starts = self._active_starts.get(key)
                if starts:
                    start_ts = starts.pop()
                    duration_ns = max(0, ev.timestamp_ns - start_ts)

                    if key not in self.stats:
                        self.stats[key[0]] = FunctionStats(func_name=ev.func_name, filename=ev.filename)

                    has_err = ev.event_type == "UNWIND"
                    self.stats[key[0]].add_duration(duration_ns, has_error=has_err)

    def get_summary(self) -> Dict[str, dict]:
        summary = {}
        for func_name, stat in self.stats.items():
            summary[func_name] = {
                "calls": stat.call_count,
                "errors": stat.error_count,
                "avg_ms": round(stat.avg_time_ms, 4),
                "min_ms": round(stat.min_time_ns / 1_000_000, 4),
                "max_ms": round(stat.max_time_ns / 1_000_000, 4),
                "p50_ms": round(stat.percentile_ms(50), 4),
                "p95_ms": round(stat.percentile_ms(95), 4),
                "p99_ms": round(stat.percentile_ms(99), 4),
            }
        return summary
