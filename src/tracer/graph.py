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
# CallGraphAggregator: Directed execution graph visualizer and tree generator.
