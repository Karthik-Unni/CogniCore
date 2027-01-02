"""Deterministic, standalone navigation for a caller's world graph."""

from collections.abc import Iterable
from dataclasses import dataclass
from heapq import heappop, heappush
from math import isfinite


def _validate_id(value: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("node ID must be a nonempty string")


@dataclass(frozen=True, slots=True)
class NavigationNode:
    id: str

    def __post_init__(self) -> None:
        _validate_id(self.id)


@dataclass(frozen=True, slots=True)
class NavigationEdge:
    """A directed connection; add the reverse edge for two-way movement."""

    source: str
    target: str
    cost: float

    def __post_init__(self) -> None:
        _validate_id(self.source)
        _validate_id(self.target)
        if isinstance(self.cost, bool) or not isinstance(self.cost, (int, float)):
            raise ValueError("edge cost must be a finite nonnegative number")
        try:
            cost = float(self.cost)
        except OverflowError as exc:
            raise ValueError("edge cost must be a finite nonnegative number") from exc
        if not isfinite(cost) or cost < 0:
            raise ValueError("edge cost must be a finite nonnegative number")
        object.__setattr__(self, "cost", cost)


@dataclass(frozen=True, slots=True)
class Route:
    """A reachable path, or an empty path and None cost when unreachable."""

    path: tuple[str, ...]
    cost: float | None

    @property
    def reachable(self) -> bool:
        return self.cost is not None


@dataclass(frozen=True, slots=True, init=False)
class NavigationGraph:
    """An immutable graph snapshot, independent of world and MOVE execution."""

    nodes: tuple[NavigationNode, ...]
    edges: tuple[NavigationEdge, ...]

    def __init__(self, nodes: Iterable[NavigationNode], edges: Iterable[NavigationEdge]):
        nodes = tuple(nodes)
        edges = tuple(edges)
        ids = {node.id for node in nodes}
        if len(ids) != len(nodes):
            raise ValueError("duplicate node ID")
        if any(edge.source not in ids or edge.target not in ids for edge in edges):
            raise ValueError("edge references an unknown node")
        object.__setattr__(self, "nodes", nodes)
        object.__setattr__(self, "edges", edges)

    def shortest_route(self, start: str, goal: str) -> Route:
        """Dijkstra with stable ID ordering for equally distant frontier nodes.

        Equal-cost alternatives retain the first predecessor discovered. Sorted
        outgoing edges and the (cost, node ID) heap make this independent of input
        order. Unknown endpoints are invalid; disconnected known endpoints are
        unreachable. Costs use floating-point arithmetic.
        """
        adjacency: dict[str, list[NavigationEdge]] = {node.id: [] for node in self.nodes}
        if start not in adjacency or goal not in adjacency:
            raise ValueError("route endpoint is an unknown node")
        for edge in self.edges:
            adjacency[edge.source].append(edge)
        for outgoing in adjacency.values():
            outgoing.sort(key=lambda edge: (edge.target, edge.cost))

        distances = {start: 0.0}
        previous: dict[str, str] = {}
        frontier = [(0.0, start)]
        while frontier:
            cost, current = heappop(frontier)
            if cost != distances[current]:
                continue  # A cheaper path replaced this heap entry.
            if current == goal:
                if not isfinite(cost):
                    raise OverflowError("shortest route cost exceeds finite float range")
                path = [goal]
                while path[-1] != start:
                    path.append(previous[path[-1]])
                return Route(tuple(reversed(path)), cost)
            for edge in adjacency[current]:
                candidate = cost + edge.cost
                if edge.target not in distances or candidate < distances[edge.target]:
                    distances[edge.target] = candidate
                    previous[edge.target] = current
                    heappush(frontier, (candidate, edge.target))

        return Route((), None)
