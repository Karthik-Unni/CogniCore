from dataclasses import FrozenInstanceError
from itertools import permutations
from random import Random

import pytest

from cognicore.navigation import NavigationEdge, NavigationGraph, NavigationNode, Route


def graph(ids, edges):
    return NavigationGraph(
        (NavigationNode(node_id) for node_id in ids),
        (NavigationEdge(*edge) for edge in edges),
    )


def test_weighted_route_beats_shorter_hop_count():
    nav = graph(
        ["courtyard", "hall", "kitchen", "doorway"],
        [
            ("courtyard", "kitchen", 9),
            ("courtyard", "hall", 2),
            ("hall", "doorway", 1),
            ("doorway", "kitchen", 3),
        ],
    )
    assert nav.shortest_route("courtyard", "kitchen") == Route(
        ("courtyard", "hall", "doorway", "kitchen"), 6
    )


def test_directed_edges_and_disconnected_nodes():
    nav = graph(["a", "b", "c"], [("a", "b", 2)])
    assert nav.shortest_route("a", "b").reachable
    for start, goal in [("b", "a"), ("a", "c")]:
        route = nav.shortest_route(start, goal)
        assert route == Route((), None)
        assert not route.reachable


def test_start_equals_goal():
    assert graph(["a"], []).shortest_route("a", "a") == Route(("a",), 0)


def test_zero_cost_cycles_self_loops_and_parallel_edges():
    nav = graph(
        ["a", "b", "c"],
        [("a", "a", 0), ("a", "b", 3), ("a", "b", 0), ("b", "a", 0), ("b", "c", 2)],
    )
    assert nav.shortest_route("a", "c") == Route(("a", "b", "c"), 2)


def test_equal_cost_routes_are_stable_under_input_permutations():
    edges = [("s", "b", 1), ("s", "a", 1), ("b", "t", 2), ("a", "t", 2)]
    for ordered in permutations(edges):
        for ids in (["s", "a", "b", "t"], ["t", "b", "a", "s"]):
            assert graph(ids, ordered).shortest_route("s", "t") == Route(("s", "a", "t"), 3)


def test_cheaper_path_replaces_stale_heap_entry():
    nav = graph(["s", "a", "b", "t"], [("s", "a", 9), ("s", "b", 1), ("b", "a", 1), ("a", "t", 1)])
    assert nav.shortest_route("s", "t") == Route(("s", "b", "a", "t"), 3)


@pytest.mark.parametrize(
    "cost", [-1, float("nan"), float("inf"), -float("inf"), True, "2", None, 10**400]
)
def test_invalid_costs(cost):
    with pytest.raises(ValueError, match="finite nonnegative"):
        NavigationEdge("a", "b", cost)


@pytest.mark.parametrize("node_id", ["", "  ", None, 1])
def test_invalid_node_ids(node_id):
    with pytest.raises(ValueError, match="node ID"):
        NavigationNode(node_id)


def test_rejects_duplicate_nodes_and_unknown_edge_references():
    with pytest.raises(ValueError, match="duplicate"):
        graph(["a", "a"], [])
    for edges in [[("a", "missing", 1)], [("missing", "a", 1)]]:
        with pytest.raises(ValueError, match="unknown node"):
            graph(["a"], edges)


def test_unknown_route_endpoints_are_not_disconnected_nodes():
    nav = graph(["a"], [])
    for start, goal in [("missing", "a"), ("a", "missing")]:
        with pytest.raises(ValueError, match="unknown node"):
            nav.shortest_route(start, goal)


def test_input_mutations_and_other_graphs_cannot_change_route():
    nodes = [NavigationNode("a"), NavigationNode("b")]
    edges = [NavigationEdge("a", "b", 4)]
    nav = NavigationGraph(nodes, edges)
    nodes.clear()
    edges.clear()
    assert nav.shortest_route("a", "b") == Route(("a", "b"), 4)
    assert not graph(["a", "b"], []).shortest_route("a", "b").reachable
    assert nav.shortest_route("a", "b").cost == 4


def test_records_and_graph_are_frozen():
    nav = graph(["a", "b"], [("a", "b", 1)])
    route = nav.shortest_route("a", "b")
    for obj, attr, value in [
        (nav.nodes[0], "id", "c"),
        (nav.edges[0], "cost", 2),
        (nav, "edges", ()),
        (route, "path", ()),
    ]:
        with pytest.raises(FrozenInstanceError):
            setattr(obj, attr, value)


def test_cost_overflow_is_explicit_and_does_not_hide_finite_routes():
    edges = [("a", "b", 1e308), ("b", "c", 1e308)]
    with pytest.raises(OverflowError, match="finite float range"):
        graph(["a", "b", "c"], edges).shortest_route("a", "c")
    nav = graph(["a", "b", "c"], [*edges, ("a", "c", 1.5e308)])
    assert nav.shortest_route("a", "c") == Route(("a", "c"), 1.5e308)


def test_tiny_graphs_match_exhaustive_simple_paths():
    rng = Random(25)
    ids = ["a", "b", "c", "d", "e"]
    for _ in range(40):
        edges = [
            (a, b, rng.randrange(5)) for a in ids for b in ids if a != b and rng.random() < 0.35
        ]
        costs = {(a, b): cost for a, b, cost in edges}
        nav = graph(ids, edges)
        for start in ids:
            for goal in ids:
                if start == goal:
                    expected = 0
                else:
                    candidates = []
                    middle = [node for node in ids if node not in (start, goal)]
                    for count in range(len(middle) + 1):
                        for via in permutations(middle, count):
                            path = (start, *via, goal)
                            pairs = list(zip(path, path[1:]))
                            if all(pair in costs for pair in pairs):
                                candidates.append(sum(costs[pair] for pair in pairs))
                    expected = min(candidates, default=None)
                result = nav.shortest_route(start, goal)
                assert result.cost == expected
                if result.reachable:
                    assert result.path[0] == start and result.path[-1] == goal
                    assert len(set(result.path)) == len(result.path)
                    assert (
                        sum(costs[pair] for pair in zip(result.path, result.path[1:])) == expected
                    )
                else:
                    assert result.path == ()
