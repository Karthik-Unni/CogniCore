import copy
import json
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from cognicore.contracts import Action, WorldDefinition
from cognicore.goals.goal_types import Goal
from cognicore.llm.client import LLMClient
from cognicore.memory.manager import MemoryManager
from cognicore.memory.memory_types import MemoryType
from cognicore.persistence import Conflict, WorldRepository
from cognicore.rag.vector_store import SQLiteVectorStore
from cognicore.simulation.orchestrator import SimulationOrchestrator
from cognicore.state import CharacterDefinition, capture, restore
from cognicore.world.environment import World


@pytest.fixture
def engine():
    with SQLiteVectorStore(":memory:") as store:
        sim = SimulationOrchestrator(World(WorldDefinition(id="test", locations=["hub", "away"])))
        for key in ["a", "b", "c"]:
            spec = CharacterDefinition(id=key, name=key)
            sim.register_character(spec.build(store))
        yield sim, store


def test_empty_and_completed_goals_idle(engine):
    sim, store = engine
    sim.agents["b"].goals = [Goal(id="done", description="Finished", is_completed=True)]
    sim.step()
    assert all(a.last_action["type"] == "IDLE" for a in sim.agents.values())
    assert sim.tick == 1


def test_decay_once_and_reflection_does_not_decay(engine):
    sim, store = engine
    agent = sim.agents["a"]
    agent.emotions.current_emotions["fear"] = 0.8
    expected = copy.deepcopy(agent.emotions)
    expected.tick()
    agent.reflect(0)
    assert agent.emotions.current_emotions["fear"] == 0.8
    sim.step()
    assert agent.emotions.get_state() == expected.get_state()


def test_short_term_restores_latest_matching_type_and_consolidation(engine):
    sim, store = engine
    manager = MemoryManager("a", store, max_short_term=3)
    for i in range(6):
        manager.add_memory(f"short {i}", MemoryType.SHORT_TERM, timestamp=i)
        manager.add_memory(f"secret {i}", MemoryType.SECRET, timestamp=i + 100)
    assert [m.content for m in MemoryManager("a", store, 3).get_short_term_memories()] == [
        "short 3",
        "short 4",
        "short 5",
    ]
    manager.consolidate_memories(timestamp=200)
    assert not MemoryManager("a", store, 3).get_short_term_memories()
    count = len(store.list_memories("a", "long_term"))
    MemoryManager("a", store, 3).consolidate_memories(timestamp=201)
    assert len(store.list_memories("a", "long_term")) == count == 1
    summary = store.list_memories("a", "long_term")[0]
    assert "short 0" in summary["content"] and len(summary["metadata"]["source_ids"]) == 6
    resumed, resumed_store = restore(capture(sim, store).model_dump(mode="json"))
    try:
        assert not resumed.agents["a"].memory.get_short_term_memories()
        assert len(resumed.agents["a"].memory.get_secrets()) == 6
    finally:
        resumed_store.close()


def test_consolidation_rolls_back_on_failure(engine, monkeypatch):
    sim, store = engine
    memory = sim.agents["a"].memory
    memory.add_memory("original", MemoryType.SHORT_TERM)
    before = store.list_memories()
    monkeypatch.setattr(store, "update_metadata", Mock(side_effect=RuntimeError("disk error")))
    with pytest.raises(RuntimeError):
        memory.consolidate_memories()
    assert store.list_memories() == before
    assert memory.get_short_term_memories()[0].content == "original"


def test_secret_disclosure_persists_and_does_not_repeat(engine):
    sim, store = engine
    a, b = sim.agents["a"], sim.agents["b"]
    a.relationships.update_batch("b", {"trust": 0.9, "friendship": 0.9})
    secret = a.memory.add_secret("private fact", 0.5, 0.5, 0, [])
    sim.submit_action("a", {"type": "TALK", "target": "b"})
    assert a.memory.get_secrets()[0].metadata["exposed_to"] == ["b"]
    assert b.memory.get_secrets()[0].metadata["original_secret_id"] == secret.id
    resumed, new_store = restore(capture(sim, store))
    try:
        resumed.submit_action("a", {"type": "TALK", "target": "b"})
        assert len(resumed.agents["b"].memory.get_secrets()) == 1
        assert not resumed.agents["c"].memory.get_secrets()
    finally:
        new_store.close()


@pytest.mark.parametrize(
    "action",
    [
        {"type": "HACK"},
        {"type": "MOVE", "target": "missing"},
        {"type": "TALK", "target": "a"},
        {"type": "TALK", "target": "missing"},
        {"type": "IDLE", "target": "b"},
        {"type": "INTERACT", "target": "missing"},
        {"type": "SEARCH", "target": "away"},
    ],
)
def test_invalid_action_does_not_mutate(engine, action):
    sim, store = engine
    before = capture(sim, store).model_dump()
    with pytest.raises(ValueError):
        sim.submit_action("a", action)
    assert capture(sim, store).model_dump() == before


def test_generic_planner_and_completion(engine):
    sim, store = engine
    a = sim.agents["a"]
    a.goals = [
        Goal(
            id="travel",
            description="Inspect the station",
            action=Action(type="MOVE", target="away"),
            completion={"world.current_location": "away"},
        )
    ]
    sim.step()
    assert sim.world.agent_placements["a"] == "away"
    sim.step()
    assert a.goals[0].is_completed
    assert a.last_action["type"] == "IDLE"


def test_snapshot_full_roundtrip_and_rng(engine):
    sim, store = engine
    sim.world.flags["power"] = True
    sim.agents["a"].goals = [Goal(id="done", description="Done", is_completed=True)]
    sim.step()
    snapshot = capture(sim, store)
    resumed, other = restore(json.loads(snapshot.model_dump_json()))
    try:
        assert capture(resumed, other) == snapshot
        assert [sim.rng.random() for _ in range(30)] == [resumed.rng.random() for _ in range(30)]
        resumed.agents["a"].personality["honesty"] = 0.1
        assert sim.agents["a"].personality != resumed.agents["a"].personality
    finally:
        other.close()


@pytest.mark.parametrize(
    "change",
    [
        lambda x: x.update(schema_version=99),
        lambda x: x["placements"].update(a="missing"),
        lambda x: x["characters"][0]["emotions"].update(fear=2),
        lambda x: x.update(rng_state=[3, [0], None]),
        lambda x: x["characters"][0]["relationships"].update(missing={"trust": 0.5}),
    ],
)
def test_invalid_restore_rejected(engine, change):
    data = capture(*engine).model_dump(mode="json")
    change(data)
    with pytest.raises((ValueError, ValidationError)):
        restore(data)


def test_repository_atomicity_and_conflict(engine, tmp_path):
    sim, store = engine
    repo = WorldRepository(tmp_path)
    repo.commit(sim, store, 0, "created")
    before = repo.load("test")

    def broken(sim, store):
        sim.step()
        raise ValueError("failed")

    with pytest.raises(ValueError):
        repo.mutate("test", broken, "tick")
    assert repo.load("test") == before
    repo.mutate("test", lambda sim, store: sim.step(), "tick", 1)
    with pytest.raises(Conflict):
        repo.commit(sim, store, 1, "stale")
    assert repo.load("test").tick == 1
    assert len(repo.replay("test", 0)[1]) == 2
    with pytest.raises(ValueError):
        repo.load("../outside")


def test_provider_failure_is_observable_and_generic(monkeypatch):
    client = LLMClient()
    client.provider = "openai"
    monkeypatch.setattr(client, "_generate_openai", Mock(side_effect=TimeoutError("sensitive")))
    output = json.loads(client.generate("plan", json_mode=True))
    assert output["action"]["type"] == "IDLE"
    assert client.degraded


def test_provider_embedding_shape_and_dimension_fallback():
    client = SimpleNamespace(provider="gemini", config={}, client=Mock())
    client.client.models.embed_content.return_value = SimpleNamespace(
        embeddings=[SimpleNamespace(values=[0.2, 0.3, 0.4])]
    )
    with SQLiteVectorStore(":memory:", client) as store:
        assert store._get_api_embedding("hello") == [0.2, 0.3, 0.4]
        memory = MemoryManager("a", store)
        memory.add_memory("garden plants", MemoryType.EPISODIC)
        client.client.models.embed_content.return_value = SimpleNamespace(
            embeddings=[SimpleNamespace(values=[0.2, 0.3])]
        )
        assert memory.query_memories("garden")[0].content == "garden plants"
        with pytest.raises(ValueError):
            store._cosine_similarity([1], [1, 2])


def test_gemini_generate_contract():
    client = LLMClient()
    client.provider = "gemini"
    client.client = Mock()
    client.client.models.generate_content.return_value = SimpleNamespace(text='{"ok":true}')
    assert client.generate("test", "instruction", json_mode=True) == '{"ok":true}'
    assert (
        client.client.models.generate_content.call_args.kwargs["config"]["response_mime_type"]
        == "application/json"
    )


def test_concurrent_commits_do_not_lose_updates(engine, tmp_path):
    sim, store = engine
    repo = WorldRepository(tmp_path)
    repo.commit(sim, store, 0, "created")

    def advance(_):
        try:
            WorldRepository(tmp_path).mutate(
                "test", lambda sim, store: sim.step(), "tick", expected_revision=1
            )
            return "ok"
        except Conflict:
            return "conflict"

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(advance, range(2))) == ["conflict", "ok"]
    assert repo.load("test").tick == 1


def test_snapshot_capacity_rejection_atomic(engine, tmp_path):
    sim, store = engine
    repo = WorldRepository(tmp_path)
    repo.commit(sim, store, 0, "created")
    before = repo.load("test")
    repo.max_snapshot_bytes = 100
    with pytest.raises(ValueError):
        repo.mutate("test", lambda sim, store: sim.step(), "tick")
    assert repo.load("test") == before
    assert len(repo.replay("test", 0)[1]) == 1


def test_configuration_and_public_state_do_not_alias(engine):
    sim, store = engine
    definition = WorldDefinition()
    first, second = World(definition), World(definition)
    first.definition.events.clear()
    first.definition.locations.append("new")
    assert second.definition.locations == ["hub"]
    agent = sim.agents["a"]
    state = agent.get_agent_state()
    state["personality"]["greed"] = 0.99
    state["last_action"]["type"] = "MOVE"
    assert "greed" not in agent.personality
    assert agent.last_action["type"] == "IDLE"


def test_secrets_not_lost_beyond_retrieval_top_100(engine):
    sim, store = engine
    memory = sim.agents["a"].memory
    for i in range(105):
        memory.add_memory(f"ordinary {i}", MemoryType.EPISODIC)
    memory.add_secret("rare secret", 0.5, 0.5, 0, [])
    assert [s.content for s in memory.get_secrets()] == ["rare secret"]


@pytest.mark.parametrize(
    "output",
    ["not JSON", '{"action":{"type":"INVALID"}}', '{"action":{"type":"MOVE","target":"missing"}}'],
)
def test_bad_provider_plans_cannot_mutate_invalid_targets(engine, output):
    sim, store = engine
    agent = sim.agents["a"]
    agent.goals = [Goal(id="wait", description="Wait", action=Action(type="IDLE"))]
    agent.planner.llm_client = SimpleNamespace(provider="test", generate=Mock(return_value=output))
    sim.step()
    assert agent.last_action["type"] == "IDLE"
    assert sim.world.agent_placements["a"] == "hub"


def test_custom_actions_events_and_weighted_goals():
    from cognicore.contracts import ActionDefinition, EventDefinition, WorldObject

    definition = WorldDefinition(
        id="space",
        locations=["station"],
        objects=[WorldObject(id="console", name="Console", location="station")],
        events={
            "repair": EventDefinition(emotions={"happiness": 0.2}, relationships={"respect": 0.3})
        },
    )
    definition.actions["THANK"] = ActionDefinition(
        target_kind="character", relationships={"trust": 0.2}
    )
    with SQLiteVectorStore(":memory:") as store:
        sim = SimulationOrchestrator(World(definition))
        for key in ["a", "b"]:
            sim.register_character(CharacterDefinition(id=key, name=key).build(store))
        sim.submit_action("a", {"type": "THANK", "target": "b"})
        assert sim.agents["a"].relationships.get_relationship("b")["trust"] == 0.2
        sim.submit_event(
            {"type": "repair", "description": "Console repaired", "targets": ["a"], "source": "b"}
        )
        assert sim.agents["a"].relationships.get_relationship("b")["respect"] == 0.3
        goal = Goal(id="repair", description="Repair", conditions={"world.flags.urgency": 0.5})
        assert goal.evaluate_priority({"flags": {"urgency": 2}}, {}) == 1.5
        before = capture(sim, store)
        with pytest.raises(ValueError):
            sim.submit_event(
                {
                    "type": "repair",
                    "description": "Bad target",
                    "targets": ["a", "missing"],
                    "source": "b",
                }
            )
        assert capture(sim, store) == before


def test_third_party_secret_cannot_be_repeated(engine):
    sim, store = engine
    a, b, c = (sim.agents[key] for key in ["a", "b", "c"])
    a.relationships.update_batch("b", {"trust": 1})
    a.memory.add_secret("hidden location", 0.5, 0.5, 0, [])
    sim.submit_action("a", {"type": "TALK", "target": "b"})
    b.relationships.update_batch("a", {"friendship": -1, "loyalty": -1})
    b.relationships.update_batch("c", {"trust": 1, "friendship": 1})
    sim.submit_action("b", {"type": "TALK", "target": "c"})
    sim.submit_action("b", {"type": "TALK", "target": "c"})
    assert len(c.memory.get_secrets()) == 1
    assert b.memory.get_secrets()[0].metadata["exposed_to"] == ["c"]


def test_legacy_clue_search_survives_restart(engine):
    sim, store = engine
    sim.world.add_clue("hub", "note", "Note", "A recorded observation", "b", secrecy=0)
    sim.submit_action("a", {"type": "SEARCH", "target": "hub"})
    resumed, other = restore(capture(sim, store))
    try:
        assert resumed.world.clues["hub"][0]["found_by"] == ["a"]
        resumed.submit_action("a", {"type": "SEARCH", "target": "hub"})
        assert len(other.list_memories("a", "episodic")) == 1
    finally:
        other.close()


def test_memory_confidence_persists(engine):
    sim, store = engine
    memory = sim.agents["a"].memory.add_memory(
        "uncertain fact", MemoryType.EPISODIC, metadata={"confidence": 0.4}
    )
    assert (
        memory.confidence == sim.agents["a"].memory.query_memories("uncertain")[0].confidence == 0.4
    )
