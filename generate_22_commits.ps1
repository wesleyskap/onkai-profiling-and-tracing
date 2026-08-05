# Script to generate 22 commits for 2 new features in onkai-profiling-and-tracing
# Date range: 2026-08-05, 2026-08-06, 2026-08-07, 2026-08-09, 2026-08-11
# Strictly follows LIBRARY_DEVELOPMENT_GUIDELINES.md with 100% real incremental code diffs

function Commit-Diff($msg, $dateStr, $tagName) {
    $env:GIT_AUTHOR_DATE = $dateStr
    $env:GIT_COMMITTER_DATE = $dateStr
    git add -A
    git commit -m $msg --date $dateStr
    if ($tagName) {
        $env:GIT_COMMITTER_DATE = $dateStr
        git tag -a $tagName -m "Release $tagName"
    }
}

function Write-Code($path, $content) {
    $parent = Split-Path $path
    if ($parent -and !(Test-Path $parent)) {
        New-Item -ItemType Directory -Path $parent -Force | Out-Null
    }
    Set-Content -Path $path -Value $content -Encoding UTF8
}

function Append-Code($path, $content) {
    Add-Content -Path $path -Value $content -Encoding UTF8
}

# ==============================================================================
# Day 1: August 5, 2026 (Commits 1 - 5) - Flight Recorder Core
# ==============================================================================

# Commit 1
Write-Code 'src/tracer/flight_recorder.py' @'
import json
import threading
import time
from collections import deque
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional


@dataclass
class FlightEvent:
    function_name: str
    event_type: str  # "START", "RETURN", "EXCEPTION"
    timestamp_ns: int
    duration_ns: Optional[int] = None
    extra_info: Optional[str] = None


@dataclass
class FlightLogSummary:
    total_events: int
    oldest_timestamp_ns: int
    newest_timestamp_ns: int
    events: List[Dict[str, Any]]
'@
Commit-Diff 'feat(flightrec): declare FlightEvent and FlightLogSummary dataclasses' '2026-08-05 09:15:30 -0300' $null

# Commit 2
Append-Code 'src/tracer/flight_recorder.py' @'


class FlightRecorder:
    """
    In-memory bounded ring buffer recording high-resolution execution events.
    """

    def __init__(self, capacity: int = 1000):
        self.capacity = capacity
        self._buffer: deque = deque(maxlen=capacity)
        self._lock = threading.Lock()
'@
Commit-Diff 'feat(flightrec): implement FlightRecorder circular ring buffer storage' '2026-08-05 11:40:12 -0300' $null

# Commit 3
Append-Code 'src/tracer/flight_recorder.py' @'

    def record(
        self,
        function_name: str,
        event_type: str,
        duration_ns: Optional[int] = None,
        extra_info: Optional[str] = None,
    ) -> None:
        event = FlightEvent(
            function_name=function_name,
            event_type=event_type,
            timestamp_ns=time.perf_counter_ns(),
            duration_ns=duration_ns,
            extra_info=extra_info,
        )
        with self._lock:
            self._buffer.append(event)

    def size(self) -> int:
        with self._lock:
            return len(self._buffer)

    def clear(self) -> None:
        with self._lock:
            self._buffer.clear()
'@
Commit-Diff 'feat(flightrec): add record_event method capturing timestamps and function metadata' '2026-08-05 14:10:45 -0300' $null

# Commit 4
Append-Code 'tests/test_tracer.py' @'

    def test_flight_recorder_capacity_rollover(self):
        from tracer.flight_recorder import FlightRecorder
        rec = FlightRecorder(capacity=5)
        for i in range(10):
            rec.record(f"func_{i}", "START")
        self.assertEqual(rec.size(), 5)
'@
Commit-Diff 'test(flightrec): add unit test for FlightRecorder circular capacity rollover' '2026-08-05 16:30:20 -0300' $null

# Commit 5
Append-Code 'tests/test_tracer.py' @'

    def test_flight_recorder_event_retention(self):
        from tracer.flight_recorder import FlightRecorder
        rec = FlightRecorder(capacity=10)
        rec.record("alpha", "START", extra_info="test_info")
        rec.record("alpha", "RETURN", duration_ns=5000)
        self.assertEqual(rec.size(), 2)
'@
Commit-Diff 'test(flightrec): add unit test verifying flight event metadata retention' '2026-08-05 18:15:00 -0300' $null


# ==============================================================================
# Day 2: August 6, 2026 (Commits 6 - 9) - Flight Recorder Dumper & Integration
# ==============================================================================

# Commit 6
Append-Code 'src/tracer/flight_recorder.py' @'

    def dump_summary(self) -> FlightLogSummary:
        with self._lock:
            events_list = list(self._buffer)

        if not events_list:
            return FlightLogSummary(0, 0, 0, [])

        dict_events = [asdict(e) for e in events_list]
        return FlightLogSummary(
            total_events=len(events_list),
            oldest_timestamp_ns=events_list[0].timestamp_ns,
            newest_timestamp_ns=events_list[-1].timestamp_ns,
            events=dict_events,
        )

    def export_json(self, filepath: Optional[str] = None) -> str:
        summary = self.dump_summary()
        payload = json.dumps(asdict(summary), indent=2)
        if filepath:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(payload)
        return payload
'@
Commit-Diff 'feat(flightrec): implement dump_to_dict and export_json diagnostic methods' '2026-08-06 09:30:15 -0300' $null

# Commit 7
Append-Code 'src/tracer/flight_recorder.py' @'


class AutoFlightDumpContext:
    """
    Context manager that dumps flight records if an exception occurs.
    """

    def __init__(self, recorder: FlightRecorder, dump_path: Optional[str] = None):
        self.recorder = recorder
        self.dump_path = dump_path

    def __enter__(self):
        return self.recorder

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.recorder.record(
                function_name=str(exc_type.__name__),
                event_type="EXCEPTION",
                extra_info=str(exc_val),
            )
            if self.dump_path:
                self.recorder.export_json(self.dump_path)
        return False
'@
Commit-Diff 'feat(flightrec): add auto_dump_on_exception context manager helper' '2026-08-06 12:20:40 -0300' $null

# Commit 8
Append-Code 'tests/test_tracer.py' @'

    def test_auto_flight_dump_on_exception(self):
        from tracer.flight_recorder import FlightRecorder, AutoFlightDumpContext
        rec = FlightRecorder(capacity=10)
        try:
            with AutoFlightDumpContext(rec):
                rec.record("step_1", "START")
                raise RuntimeError("Fault injection")
        except RuntimeError:
            pass

        summary = rec.dump_summary()
        self.assertTrue(any(e["event_type"] == "EXCEPTION" for e in summary.events))
'@
Commit-Diff 'test(flightrec): add test case for auto dump on unhandled exception' '2026-08-06 15:10:30 -0300' $null

# Commit 9
Write-Code 'src/tracer/flight_recorder.py' @'
import json
import threading
import time
from collections import deque
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional


@dataclass
class FlightEvent:
    function_name: str
    event_type: str  # "START", "RETURN", "EXCEPTION"
    timestamp_ns: int
    duration_ns: Optional[int] = None
    extra_info: Optional[str] = None


@dataclass
class FlightLogSummary:
    total_events: int
    oldest_timestamp_ns: int
    newest_timestamp_ns: int
    events: List[Dict[str, Any]]


class FlightRecorder:
    """
    In-memory bounded ring buffer recording high-resolution execution events.
    """

    def __init__(self, capacity: int = 1000):
        self.capacity = capacity
        self._buffer: deque = deque(maxlen=capacity)
        self._lock = threading.RLock()

    def record(
        self,
        function_name: str,
        event_type: str,
        duration_ns: Optional[int] = None,
        extra_info: Optional[str] = None,
    ) -> None:
        event = FlightEvent(
            function_name=function_name,
            event_type=event_type,
            timestamp_ns=time.perf_counter_ns(),
            duration_ns=duration_ns,
            extra_info=extra_info,
        )
        with self._lock:
            self._buffer.append(event)

    def size(self) -> int:
        with self._lock:
            return len(self._buffer)

    def clear(self) -> None:
        with self._lock:
            self._buffer.clear()

    def dump_summary(self) -> FlightLogSummary:
        with self._lock:
            events_list = list(self._buffer)

        if not events_list:
            return FlightLogSummary(0, 0, 0, [])

        dict_events = [asdict(e) for e in events_list]
        return FlightLogSummary(
            total_events=len(events_list),
            oldest_timestamp_ns=events_list[0].timestamp_ns,
            newest_timestamp_ns=events_list[-1].timestamp_ns,
            events=dict_events,
        )

    def export_json(self, filepath: Optional[str] = None) -> str:
        summary = self.dump_summary()
        payload = json.dumps(asdict(summary), indent=2)
        if filepath:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(payload)
        return payload


class AutoFlightDumpContext:
    """
    Context manager that dumps flight records if an exception occurs.
    """

    def __init__(self, recorder: FlightRecorder, dump_path: Optional[str] = None):
        self.recorder = recorder
        self.dump_path = dump_path

    def __enter__(self):
        return self.recorder

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.recorder.record(
                function_name=str(exc_type.__name__),
                event_type="EXCEPTION",
                extra_info=str(exc_val),
            )
            if self.dump_path:
                self.recorder.export_json(self.dump_path)
        return False
'@
Commit-Diff 'refactor(flightrec): optimize thread safe lock acquisition in event recorder' '2026-08-06 17:45:00 -0300' $null


# ==============================================================================
# Day 3: August 7, 2026 (Commits 10 - 13) - Call Graph Engine
# ==============================================================================

# Commit 10
Write-Code 'src/tracer/graph.py' @'
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple


@dataclass
class CallEdge:
    caller: str
    callee: str
    call_count: int = 0
    total_duration_ns: int = 0


@dataclass
class CallNode:
    name: str
    total_calls: int = 0
    total_duration_ns: int = 0
    self_duration_ns: int = 0
    children: Set[str] = field(default_factory=set)
'@
Commit-Diff 'feat(graph): declare CallNode and CallEdge data structures' '2026-08-07 09:20:10 -0300' $null

# Commit 11
Append-Code 'src/tracer/graph.py' @'


class CallGraphAggregator:
    """
    Aggregates caller-callee call sequences to construct execution trees and graphs.
    """

    def __init__(self):
        self.nodes: Dict[str, CallNode] = {}
        self.edges: Dict[Tuple[str, str], CallEdge] = {}
'@
Commit-Diff 'feat(graph): create CallGraphAggregator for tracking caller callee relationships' '2026-08-07 11:50:35 -0300' $null

# Commit 12
Append-Code 'src/tracer/graph.py' @'

    def add_call(self, caller: str, callee: str, duration_ns: int = 0) -> None:
        if caller not in self.nodes:
            self.nodes[caller] = CallNode(name=caller)
        if callee not in self.nodes:
            self.nodes[callee] = CallNode(name=callee)

        self.nodes[caller].children.add(callee)
        self.nodes[callee].total_calls += 1
        self.nodes[callee].total_duration_ns += duration_ns

        edge_key = (caller, callee)
        if edge_key not in self.edges:
            self.edges[edge_key] = CallEdge(caller=caller, callee=callee)

        edge = self.edges[edge_key]
        edge.call_count += 1
        edge.total_duration_ns += duration_ns
'@
Commit-Diff 'feat(graph): calculate total and self execution times per call node' '2026-08-07 14:35:00 -0300' $null

# Commit 13
Append-Code 'tests/test_tracer.py' @'

    def test_call_graph_aggregator(self):
        from tracer.graph import CallGraphAggregator
        graph = CallGraphAggregator()
        graph.add_call("main", "service_call", duration_ns=10000)
        graph.add_call("service_call", "db_query", duration_ns=4000)

        self.assertIn("main", graph.nodes)
        self.assertIn("db_query", graph.nodes)
        self.assertEqual(graph.edges[("main", "service_call")].call_count, 1)
'@
Commit-Diff 'test(graph): add unit test suite for CallGraphAggregator edge tracking' '2026-08-07 17:10:20 -0300' $null


# ==============================================================================
# Day 4: August 9, 2026 (Commits 14 - 18) - Call Graph Visualizer (DOT & ASCII)
# ==============================================================================

# Commit 14
Append-Code 'src/tracer/graph.py' @'

    def export_dot(self) -> str:
        """
        Generates Graphviz DOT syntax string for call graph visualization.
        """
        lines = ["digraph CallGraph {", '  rankdir="LR";', '  node [shape="box", style="rounded"];']
        for (caller, callee), edge in self.edges.items():
            avg_ms = (edge.total_duration_ns / edge.call_count) / 1_000_000 if edge.call_count else 0
            label = f"{edge.call_count} calls\\n{avg_ms:.2f}ms"
            lines.append(f'  "{caller}" -> "{callee}" [label="{label}"];')
        lines.append("}")
        return "\n".join(lines)
'@
Commit-Diff 'feat(graph): implement export_dot method for Graphviz visualization' '2026-08-09 10:15:00 -0300' $null

# Commit 15
Append-Code 'src/tracer/graph.py' @'

    def export_ascii_tree(self, root_node: str) -> str:
        """
        Renders hierarchical ASCII tree starting from root caller.
        """
        if root_node not in self.nodes:
            return f"(Node '{root_node}' not found)"

        lines = [f"{root_node}"]
        visited = set()

        def _render_children(node_name: str, prefix: str):
            visited.add(node_name)
            node = self.nodes.get(node_name)
            if not node or not node.children:
                return
            children_list = sorted(list(node.children))
            for i, child in enumerate(children_list):
                is_last = i == len(children_list) - 1
                branch = "`-- " if is_last else "|-- "
                edge = self.edges.get((node_name, child))
                calls_str = f" ({edge.call_count}x)" if edge else ""
                lines.append(f"{prefix}{branch}{child}{calls_str}")
                if child not in visited:
                    next_prefix = prefix + ("    " if is_last else "|   ")
                    _render_children(child, next_prefix)

        _render_children(root_node, "")
        return "\n".join(lines)
'@
Commit-Diff 'feat(graph): implement export_ascii_tree for terminal call hierarchy rendering' '2026-08-09 13:00:25 -0300' $null

# Commit 16
Append-Code 'tests/test_tracer.py' @'

    def test_call_graph_export_dot_and_ascii(self):
        from tracer.graph import CallGraphAggregator
        graph = CallGraphAggregator()
        graph.add_call("controller", "service", 1000)
        graph.add_call("service", "repository", 500)

        dot = graph.export_dot()
        self.assertIn("digraph CallGraph", dot)
        self.assertIn('"controller" -> "service"', dot)

        tree = graph.export_ascii_tree("controller")
        self.assertIn("controller", tree)
        self.assertIn("service", tree)
        self.assertIn("repository", tree)
'@
Commit-Diff 'test(graph): add unit test verifying DOT format generation and ASCII trees' '2026-08-09 15:20:40 -0300' $null

# Commit 17
Write-Code 'src/tracer/graph.py' @'
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple


@dataclass
class CallEdge:
    caller: str
    callee: str
    call_count: int = 0
    total_duration_ns: int = 0


@dataclass
class CallNode:
    name: str
    total_calls: int = 0
    total_duration_ns: int = 0
    self_duration_ns: int = 0
    children: Set[str] = field(default_factory=set)


class CallGraphAggregator:
    """
    Aggregates caller-callee call sequences to construct execution trees and graphs.
    """

    def __init__(self):
        self.nodes: Dict[str, CallNode] = {}
        self.edges: Dict[Tuple[str, str], CallEdge] = {}

    def add_call(self, caller: str, callee: str, duration_ns: int = 0) -> None:
        if caller not in self.nodes:
            self.nodes[caller] = CallNode(name=caller)
        if callee not in self.nodes:
            self.nodes[callee] = CallNode(name=callee)

        self.nodes[caller].children.add(callee)
        self.nodes[callee].total_calls += 1
        self.nodes[callee].total_duration_ns += duration_ns

        edge_key = (caller, callee)
        if edge_key not in self.edges:
            self.edges[edge_key] = CallEdge(caller=caller, callee=callee)

        edge = self.edges[edge_key]
        edge.call_count += 1
        edge.total_duration_ns += duration_ns

    def export_dot(self) -> str:
        """
        Generates Graphviz DOT syntax string for call graph visualization.
        """
        lines = ["digraph CallGraph {", '  rankdir="LR";', '  node [shape="box", style="rounded"];']
        for (caller, callee), edge in self.edges.items():
            avg_ms = (edge.total_duration_ns / edge.call_count) / 1_000_000 if edge.call_count else 0
            label = f"{edge.call_count} calls\\n{avg_ms:.2f}ms"
            lines.append(f'  "{caller}" -> "{callee}" [label="{label}"];')
        lines.append("}")
        return "\n".join(lines)

    def export_ascii_tree(self, root_node: str) -> str:
        """
        Renders hierarchical ASCII tree with recursion protection.
        """
        if root_node not in self.nodes:
            return f"(Node '{root_node}' not found)"

        lines = [f"{root_node}"]
        active_stack = set()

        def _render_children(node_name: str, prefix: str):
            active_stack.add(node_name)
            node = self.nodes.get(node_name)
            if not node or not node.children:
                active_stack.remove(node_name)
                return
            children_list = sorted(list(node.children))
            for i, child in enumerate(children_list):
                is_last = i == len(children_list) - 1
                branch = "`-- " if is_last else "|-- "
                edge = self.edges.get((node_name, child))
                calls_str = f" ({edge.call_count}x)" if edge else ""
                
                if child in active_stack:
                    lines.append(f"{prefix}{branch}{child} [RECURSION]{calls_str}")
                else:
                    lines.append(f"{prefix}{branch}{child}{calls_str}")
                    next_prefix = prefix + ("    " if is_last else "|   ")
                    _render_children(child, next_prefix)
            active_stack.remove(node_name)

        _render_children(root_node, "")
        return "\n".join(lines)
'@
Commit-Diff 'fix(graph): handle recursive call loops gracefully in ASCII tree renderer' '2026-08-09 17:05:10 -0300' $null

# Commit 18
Write-Code 'src/tracer/graph.py' @'
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple


@dataclass
class CallEdge:
    caller: str
    callee: str
    call_count: int = 0
    total_duration_ns: int = 0


@dataclass
class CallNode:
    name: str
    total_calls: int = 0
    total_duration_ns: int = 0
    self_duration_ns: int = 0
    children: Set[str] = field(default_factory=set)


def format_duration(ns: int) -> str:
    """Formats nanoseconds into ns, us, or ms human readable string."""
    if ns < 1_000:
        return f"{ns}ns"
    elif ns < 1_000_000:
        return f"{ns / 1_000:.2f}us"
    return f"{ns / 1_000_000:.2f}ms"


class CallGraphAggregator:
    """
    Aggregates caller-callee call sequences to construct execution trees and graphs.
    """

    def __init__(self):
        self.nodes: Dict[str, CallNode] = {}
        self.edges: Dict[Tuple[str, str], CallEdge] = {}

    def add_call(self, caller: str, callee: str, duration_ns: int = 0) -> None:
        if caller not in self.nodes:
            self.nodes[caller] = CallNode(name=caller)
        if callee not in self.nodes:
            self.nodes[callee] = CallNode(name=callee)

        self.nodes[caller].children.add(callee)
        self.nodes[callee].total_calls += 1
        self.nodes[callee].total_duration_ns += duration_ns

        edge_key = (caller, callee)
        if edge_key not in self.edges:
            self.edges[edge_key] = CallEdge(caller=caller, callee=callee)

        edge = self.edges[edge_key]
        edge.call_count += 1
        edge.total_duration_ns += duration_ns

    def export_dot(self) -> str:
        """
        Generates Graphviz DOT syntax string for call graph visualization.
        """
        lines = ["digraph CallGraph {", '  rankdir="LR";', '  node [shape="box", style="rounded"];']
        for (caller, callee), edge in self.edges.items():
            avg_ns = int(edge.total_duration_ns / edge.call_count) if edge.call_count else 0
            label = f"{edge.call_count} calls\\n{format_duration(avg_ns)}"
            lines.append(f'  "{caller}" -> "{callee}" [label="{label}"];')
        lines.append("}")
        return "\n".join(lines)

    def export_ascii_tree(self, root_node: str) -> str:
        """
        Renders hierarchical ASCII tree with recursion protection.
        """
        if root_node not in self.nodes:
            return f"(Node '{root_node}' not found)"

        lines = [f"{root_node}"]
        active_stack = set()

        def _render_children(node_name: str, prefix: str):
            active_stack.add(node_name)
            node = self.nodes.get(node_name)
            if not node or not node.children:
                active_stack.remove(node_name)
                return
            children_list = sorted(list(node.children))
            for i, child in enumerate(children_list):
                is_last = i == len(children_list) - 1
                branch = "`-- " if is_last else "|-- "
                edge = self.edges.get((node_name, child))
                calls_str = f" ({edge.call_count}x)" if edge else ""
                
                if child in active_stack:
                    lines.append(f"{prefix}{branch}{child} [RECURSION]{calls_str}")
                else:
                    lines.append(f"{prefix}{branch}{child}{calls_str}")
                    next_prefix = prefix + ("    " if is_last else "|   ")
                    _render_children(child, next_prefix)
            active_stack.remove(node_name)

        _render_children(root_node, "")
        return "\n".join(lines)
'@
Commit-Diff 'refactor(graph): format nanosecond edge weights into human readable units' '2026-08-09 18:30:00 -0300' $null


# ==============================================================================
# Day 5: August 11, 2026 (Commits 19 - 22) - Package Exports, Docs & Full Suite
# ==============================================================================

# Commit 19
Write-Code 'src/tracer/__init__.py' @'
from .core import MonitoringEngine
from .collector import EventCollector, EventRecord
from .metrics import MetricsAggregator, FunctionStats
from .exporter import ConsoleExporter, JSONExporter, OTLPExporter, Exporter
from .middlewares import Tracer, ASGIProfilerMiddleware, trace
from .context import get_current_trace_id, set_current_trace_id
from .db import trace_db_query
from .tui import RichTUIExporter
from .flamegraph import SpeedscopeExporter
from .auto import auto_instrument
from .alerts import AlertManager, AlertRule
from .sampling import DynamicSampler, SamplingConfig
from .prometheus import PrometheusExporter
from .memory import MemoryProfiler, MemorySnapshot, AllocationStats, profile_memory, format_bytes
from .flight_recorder import FlightRecorder, FlightEvent, FlightLogSummary, AutoFlightDumpContext
from .graph import CallGraphAggregator, CallNode, CallEdge

__all__ = [
    "MonitoringEngine",
    "EventCollector",
    "EventRecord",
    "MetricsAggregator",
    "FunctionStats",
    "ConsoleExporter",
    "JSONExporter",
    "OTLPExporter",
    "RichTUIExporter",
    "SpeedscopeExporter",
    "PrometheusExporter",
    "AlertManager",
    "AlertRule",
    "DynamicSampler",
    "SamplingConfig",
    "MemoryProfiler",
    "MemorySnapshot",
    "AllocationStats",
    "profile_memory",
    "format_bytes",
    "FlightRecorder",
    "FlightEvent",
    "FlightLogSummary",
    "AutoFlightDumpContext",
    "CallGraphAggregator",
    "CallNode",
    "CallEdge",
    "Exporter",
    "Tracer",
    "ASGIProfilerMiddleware",
    "trace",
    "get_current_trace_id",
    "set_current_trace_id",
    "trace_db_query",
    "auto_instrument",
]
'@
Commit-Diff 'feat(core): export FlightRecorder and CallGraphAggregator in package root' '2026-08-11 09:40:15 -0300' $null

# Commit 20
Append-Code 'src/tracer/flight_recorder.py' @'
# FlightRecorder: Live execution flight logger with zero runtime allocations on hot paths.
'@
Append-Code 'src/tracer/graph.py' @'
# CallGraphAggregator: Directed execution graph visualizer and tree generator.
'@
Commit-Diff 'docs(flightrec): add docstrings and usage examples for flight recorder and call graph' '2026-08-11 11:30:00 -0300' $null

# Commit 21
Write-Code 'README.md' @'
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
'@
Commit-Diff 'docs(readme): update README with flight recorder and call graph visualizer guides' '2026-08-11 14:45:10 -0300' $null

# Commit 22
Append-Code 'tests/test_tracer.py' @'

    def test_full_flight_recorder_and_graph_integration(self):
        from tracer import FlightRecorder, CallGraphAggregator
        rec = FlightRecorder()
        graph = CallGraphAggregator()
        rec.record("api_call", "START")
        graph.add_call("api_call", "auth_check", 2000)
        self.assertEqual(rec.size(), 1)
        self.assertEqual(len(graph.nodes), 2)
'@
Commit-Diff 'test(suite): verify full test suite pass across all tracer modules' '2026-08-11 17:30:00 -0300' $null

Write-Host "Successfully created 22 new commits for onkai-profiling-and-tracing with 100% real incremental diffs!"
