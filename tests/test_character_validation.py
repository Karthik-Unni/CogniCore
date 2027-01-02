import math

import pytest
from pydantic import ValidationError

from cognicore.agents import agent as agent_module
from cognicore.agents.agent import Character
from cognicore.rag.vector_store import SQLiteVectorStore
from cognicore.state import CharacterDefinition


@pytest.fixture
def store():
    return SQLiteVectorStore(":memory:")


def definition(personality):
    return CharacterDefinition(id="mira", name="Mira", personality=personality)


@pytest.mark.parametrize("trait", ["honesty", "curiosity"])
@pytest.mark.parametrize(
    "value", [math.nan, math.inf, -math.inf, -0.01, 1.01, "high", None], ids=repr
)
def test_bad_values_are_rejected_before_any_subsystem_exists(store, monkeypatch, trait, value):
    created = []
    for name in ("EmotionEngine", "RelationshipManager", "MemoryManager", "RumorTracker"):
        monkeypatch.setattr(agent_module, name, lambda *a, _name=name, **k: created.append(_name))

    with pytest.raises(ValueError, match=trait) as direct:
        Character("mira", "Mira", {"greed": 0.5, trait: value}, [], store)
    assert created == []

    # CharacterDefinition rejects the same value for the same reason.
    with pytest.raises(ValidationError) as configured:
        definition({"greed": 0.5, trait: value})
    assert [e["type"] for e in direct.value.errors()] == [
        e["type"] for e in configured.value.errors()
    ]


def test_every_bad_trait_is_named(store):
    with pytest.raises(ValidationError) as error:
        Character("mira", "Mira", {"honesty": math.nan, "greed": 2, "aggression": 1}, [], store)
    assert [e["loc"] for e in error.value.errors()] == [("honesty",), ("greed",)]


def test_trait_count_has_the_same_limit_as_the_definition(store):
    traits = {f"trait{i}": 0.5 for i in range(32)}
    assert Character("mira", "Mira", traits, [], store).personality == traits
    with pytest.raises(ValidationError):
        Character("mira", "Mira", {**traits, "extra": 0.5}, [], store)
    with pytest.raises(ValidationError):
        definition({**traits, "extra": 0.5})


@pytest.mark.parametrize(
    "personality",
    [
        {},
        {"honesty": 0, "greed": 1, "aggression": 0.5},
        {"honesty": 0.9},
        {"curiosity": 0.7, "honesty": 0.2},
    ],
    ids=["no traits", "limits", "some traits", "unknown trait"],
)
def test_direct_and_configured_characters_are_equal(store, personality):
    direct = Character("mira", "Mira", personality, [], store)
    configured = definition(personality).build(store)

    assert direct.personality == configured.personality == personality
    assert direct.emotions.baselines == configured.emotions.baselines
    assert direct.emotions.decay_rates == configured.emotions.decay_rates
    assert direct.emotions.get_state() == configured.emotions.get_state()


def test_unknown_traits_are_kept_without_changing_behavior(store):
    plain = Character("mira", "Mira", {"honesty": 0.2}, [], store)
    extra = Character("mira", "Mira", {"honesty": 0.2, "curiosity": 0.7}, [], store)
    assert extra.personality["curiosity"] == 0.7
    assert extra.emotions.baselines == plain.emotions.baselines


def test_the_callers_dictionary_is_copied(store):
    personality = {"honesty": 0.9}
    character = Character("mira", "Mira", personality, [], store)
    personality["honesty"] = 0.1
    character.personality["greed"] = 0.3
    assert character.personality == {"honesty": 0.9, "greed": 0.3}
    assert personality == {"honesty": 0.1}
