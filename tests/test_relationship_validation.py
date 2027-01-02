import copy

import pytest

from cognicore.relationships.manager import RelationshipManager


@pytest.mark.parametrize("metric", ["trust", "friendship"])
@pytest.mark.parametrize("amount", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_delta_is_rejected(metric, amount):
    manager = RelationshipManager(agent_id="Dennis")

    with pytest.raises(ValueError, match="finite"):
        manager.update_metric("Marcus", metric, amount)

    assert "Marcus" not in manager.relations


@pytest.mark.parametrize("amount", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_delta_does_not_change_an_existing_edge(amount):
    manager = RelationshipManager(agent_id="Dennis")
    manager.update_metric("Marcus", "trust", 0.4)
    original = copy.deepcopy(manager.relations)

    with pytest.raises(ValueError, match="finite"):
        manager.update_metric("Marcus", "trust", amount)

    assert manager.relations == original


def test_batch_with_one_bad_delta_applies_nothing():
    manager = RelationshipManager(agent_id="Dennis")
    manager.update_metric("Marcus", "trust", 0.2)
    original = copy.deepcopy(manager.relations)

    with pytest.raises(ValueError, match="finite"):
        manager.update_batch("Marcus", {"trust": 0.5, "friendship": float("nan")})

    assert manager.relations == original


def test_batch_with_one_bad_delta_creates_no_edge_for_a_stranger():
    manager = RelationshipManager(agent_id="Dennis")

    with pytest.raises(ValueError, match="finite"):
        manager.update_batch("Stranger", {"trust": 0.5, "friendship": float("inf")})

    assert "Stranger" not in manager.relations


def test_unknown_metric_creates_no_edge():
    manager = RelationshipManager(agent_id="Dennis")

    manager.update_metric("Stranger", "admiration", 0.5)

    assert "Stranger" not in manager.relations


def test_valid_clamping_is_preserved():
    manager = RelationshipManager(agent_id="Dennis")

    manager.update_metric("Marcus", "trust", 2.0)
    assert manager.get_relationship("Marcus")["trust"] == 1.0

    manager.update_metric("Marcus", "trust", -5.0)
    assert manager.get_relationship("Marcus")["trust"] == -1.0


def test_edges_stay_directed():
    first = RelationshipManager(agent_id="A")
    second = RelationshipManager(agent_id="B")

    first.update_metric("B", "trust", 0.7)

    assert first.get_relationship("B")["trust"] == pytest.approx(0.7)
    assert second.relations == {}
