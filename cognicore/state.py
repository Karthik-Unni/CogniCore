"""Versioned, data-only snapshots. Never persist clients, callbacks or credentials."""

import random
from typing import Literal

from pydantic import Field, JsonValue, model_validator

from cognicore.agents.agent import Character
from cognicore.contracts import (
    Action,
    Contract,
    Emotion,
    Identifier,
    Label,
    Metric,
    Position,
    SignedUnit,
    Unit,
    WorldDefinition,
    WorldObject,
)
from cognicore.goals.goal_types import Goal
from cognicore.memory.manager import MemoryManager
from cognicore.rag.vector_store import SQLiteVectorStore
from cognicore.rumors.rumor_system import Rumor
from cognicore.simulation.orchestrator import SimulationOrchestrator
from cognicore.world.environment import World


class CharacterDefinition(Contract):
    id: Identifier
    name: Label
    personality: dict[str, Unit] = Field(default_factory=dict, max_length=32)
    goals: list[Goal] = Field(default_factory=list, max_length=128)
    metadata: dict[str, JsonValue] = Field(default_factory=dict, max_length=32)
    emotional_baselines: dict[Emotion, Unit] = Field(default_factory=dict)
    decay_rates: dict[Emotion, Unit] = Field(default_factory=dict)
    relationships: dict[Identifier, dict[Metric, SignedUnit]] = Field(default_factory=dict)
    location: str | None = None
    position: Position = Field(default_factory=Position)
    max_short_term: int = Field(default=10, ge=1, le=1000)

    @model_validator(mode="after")
    def unique_goals(self):
        if len({g.id for g in self.goals}) != len(self.goals):
            raise ValueError("goal IDs must be unique")
        return self

    def build(self, store):
        character = Character(
            self.id,
            self.name,
            dict(self.personality),
            [goal.model_copy(deep=True) for goal in self.goals],
            store,
            relationship_baselines=self.relationships,
            metadata=dict(self.metadata),
        )
        character.emotions.baselines.update(self.emotional_baselines)
        character.emotions.current_emotions = dict(character.emotions.baselines)
        character.emotions.decay_rates.update(self.decay_rates)
        character.memory = MemoryManager(self.id, store, self.max_short_term)
        return character


class CharacterState(Contract):
    definition: CharacterDefinition
    emotions: dict[Emotion, Unit]
    relationships: dict[Identifier, dict[Metric, SignedUnit]]
    rumors: list[Rumor]
    last_action: Action
    last_plan: list[str]
    last_reasoning: str


class MemoryRecord(Contract):
    id: str
    agent_id: Identifier
    content: str = Field(min_length=1, max_length=8000)
    importance: int = Field(ge=1, le=10)
    emotional_impact: dict[Emotion, SignedUnit]
    timestamp: float = Field(ge=0)
    tags: list[str]
    embedding: list[float] | None = None
    metadata: dict[str, JsonValue]

    @model_validator(mode="after")
    def memory_valid(self):
        MemoryManager.from_record(self.model_dump())
        return self


class ClueState(Contract):
    id: str
    name: Label
    description: str = Field(min_length=1, max_length=8000)
    owner: Identifier
    secrecy: Unit
    found_by: list[Identifier] = Field(default_factory=list, max_length=256)


class Snapshot(Contract):
    schema_version: Literal[1] = 1
    definition: WorldDefinition
    tick: int = Field(ge=0)
    revision: int = Field(ge=0)
    characters: list[CharacterState] = Field(max_length=256)
    placements: dict[Identifier, str]
    positions: dict[Identifier, Position]
    objects: list[WorldObject]
    flags: dict[str, JsonValue]
    clues: dict[str, list[ClueState]]
    event_log: list[dict[str, JsonValue]] = Field(max_length=100)
    legacy: dict[str, JsonValue] = Field(default_factory=dict)
    memories: list[MemoryRecord]
    rng_state: tuple[int, tuple[int, ...], float | None]

    @model_validator(mode="after")
    def consistent(self):
        ids = {c.definition.id for c in self.characters}
        if len(ids) != len(self.characters):
            raise ValueError("duplicate character IDs")
        if set(self.placements) != ids or set(self.positions) != ids:
            raise ValueError("every character needs exactly one placement and position")
        if any(loc not in self.definition.locations for loc in self.placements.values()):
            raise ValueError("unknown placement")
        if len({o.id for o in self.objects}) != len(self.objects):
            raise ValueError("duplicate objects")
        if any(o.location not in self.definition.locations for o in self.objects):
            raise ValueError("unknown object location")
        if set(self.clues) != set(self.definition.locations):
            raise ValueError("clue locations do not match world")
        for clues in self.clues.values():
            if len({clue.id for clue in clues}) != len(clues):
                raise ValueError("duplicate clue IDs")
            if any(clue.owner not in ids or not set(clue.found_by).issubset(ids) for clue in clues):
                raise ValueError("unknown clue reference")
        if len({m.id for m in self.memories}) != len(self.memories):
            raise ValueError("duplicate memory IDs")
        if any(m.agent_id not in ids for m in self.memories):
            raise ValueError("orphaned memory")
        emotion_keys = {"anger", "fear", "suspicion", "happiness", "trust", "guilt", "confidence"}
        for character in self.characters:
            spec = character.definition
            if (
                spec.location != self.placements[spec.id]
                or spec.position != self.positions[spec.id]
            ):
                raise ValueError("character and world position disagree")
            if (
                set(character.emotions) != emotion_keys
                or set(spec.emotional_baselines) != emotion_keys
            ):
                raise ValueError("incomplete emotion state")
            if set(spec.decay_rates) != emotion_keys:
                raise ValueError("incomplete decay configuration")
            if not set(character.relationships).issubset(ids) or not set(
                spec.relationships
            ).issubset(ids):
                raise ValueError("unknown relationship target")
            if len({r.id for r in character.rumors}) != len(character.rumors):
                raise ValueError("duplicate rumor knowledge")
            metrics = {"trust", "respect", "fear", "friendship", "rivalry", "loyalty"}
            if any(set(relation) != metrics for relation in character.relationships.values()):
                raise ValueError("incomplete relationship state")
            for rumor in character.rumors:
                if rumor.origin_agent_id not in ids or rumor.about_agent_id not in ids:
                    raise ValueError("unknown rumor reference")
        for memory in self.memories:
            if memory.metadata.get("memory_type") == "secret":
                subject = memory.metadata.get("subject", memory.agent_id)
                exposed = memory.metadata.get("exposed_to", [])
                if (
                    not isinstance(subject, str)
                    or subject not in ids
                    or not isinstance(exposed, list)
                    or any(not isinstance(item, str) for item in exposed)
                    or not set(exposed).issubset(ids)
                ):
                    raise ValueError("invalid secret references")
                for key in ("secrecy_level", "expose_penalty"):
                    value = memory.metadata.get(key, 0.5)
                    if not isinstance(value, (int, float)) or not 0 <= value <= 1:
                        raise ValueError("invalid secret threshold")
        random.Random().setstate(self.rng_state)
        return self


def capture(simulation, store):
    world = simulation.world
    characters = []
    for agent in simulation.agents.values():
        definition = CharacterDefinition(
            id=agent.id,
            name=agent.name,
            personality=agent.personality,
            goals=agent.goals,
            metadata=agent.metadata,
            emotional_baselines=agent.emotions.baselines,
            decay_rates=agent.emotions.decay_rates,
            relationships=agent.relationships.baselines,
            location=world.agent_placements[agent.id],
            position=world.positions[agent.id],
            max_short_term=agent.memory.max_short_term,
        )
        characters.append(
            CharacterState(
                definition=definition,
                emotions=agent.emotions.get_state(),
                relationships=agent.relationships.get_all_relationships(),
                rumors=agent.rumors.get_rumors_to_share(),
                last_action=agent.last_action,
                last_plan=agent.last_plan,
                last_reasoning=agent.last_reasoning,
            )
        )
    return Snapshot(
        definition=world.definition,
        tick=simulation.tick,
        revision=simulation.revision,
        characters=characters,
        placements=world.agent_placements,
        positions=world.positions,
        objects=list(world.objects.values()),
        flags=world.flags,
        clues=world.clues,
        event_log=world.event_log,
        memories=store.list_memories(),
        rng_state=simulation.rng.getstate(),
        legacy={
            "murder_discovered": world.murder_discovered,
            "victim_id": world.victim_id,
            "killer_id": world.killer_id,
        },
    ).model_copy(deep=True)


def restore(data):
    # Validate even existing model instances; mutable nested dictionaries may have changed.
    snapshot = Snapshot.model_validate(data.model_dump() if isinstance(data, Snapshot) else data)
    store = SQLiteVectorStore(":memory:")
    try:
        store.import_memories([m.model_dump() for m in snapshot.memories])
        world = World(snapshot.definition.model_copy(deep=True))
        simulation = SimulationOrchestrator(world)
        for saved in snapshot.characters:
            agent = saved.definition.build(store)
            simulation.register_character(
                agent, saved.definition.location, saved.definition.position
            )
            agent.emotions.current_emotions = dict(saved.emotions)
            agent.relationships.relations = {
                key: dict(value) for key, value in saved.relationships.items()
            }
            agent.rumors.known_rumors = {r.id: r.model_copy(deep=True) for r in saved.rumors}
            agent.last_action = saved.last_action.model_dump()
            agent.last_plan = list(saved.last_plan)
            agent.last_reasoning = saved.last_reasoning
        world.flags = snapshot.model_dump()["flags"]
        world.clues = snapshot.model_dump()["clues"]
        world.event_log = snapshot.model_dump()["event_log"]
        world.objects = {obj.id: obj.model_copy(deep=True) for obj in snapshot.objects}
        for key in ("murder_discovered", "victim_id", "killer_id"):
            if key in snapshot.legacy:
                setattr(world, key, snapshot.legacy[key])
        simulation.tick = snapshot.tick
        simulation.revision = snapshot.revision
        simulation.rng.setstate(snapshot.rng_state)
        return simulation, store
    except Exception:
        store.close()
        raise
