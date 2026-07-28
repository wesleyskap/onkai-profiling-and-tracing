import time
from typing import Dict
from .exporter import Exporter

try:
    from rich.console import Console
    from rich.table import Table
    from rich.live import Live
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False


class RichTUIExporter(Exporter):
    """
    Interactive Real-time Terminal UI Exporter using Rich.
    """

    def __init__(self, refresh_rate: float = 0.5):
        self.refresh_rate = refresh_rate
        self.console = Console() if RICH_AVAILABLE else None

    def export(self, summary: Dict[str, dict]) -> None:
        if not RICH_AVAILABLE:
            print("\n[Warning] Rich package is not installed. Falling back to simple console.")
            return

        table = Table(title="Onkai Tracer - Real-Time Performance Monitor", show_lines=True)
        table.add_column("Function", style="cyan", no_wrap=True)
        table.add_column("Calls", style="magenta", justify="right")
        table.add_column("Errors", style="red", justify="right")
        table.add_column("Avg (ms)", style="green", justify="right")
        table.add_column("p95 (ms)", style="yellow", justify="right")
        table.add_column("p99 (ms)", style="bold yellow", justify="right")

        for func_name, data in summary.items():
            table.add_row(
                func_name,
                str(data["calls"]),
                str(data["errors"]),
                f"{data['avg_ms']:.4f}",
                f"{data['p95_ms']:.4f}",
                f"{data['p99_ms']:.4f}",
            )

        self.console.print(table)
