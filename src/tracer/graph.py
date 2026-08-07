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
