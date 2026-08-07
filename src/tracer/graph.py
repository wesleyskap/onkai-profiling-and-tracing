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
