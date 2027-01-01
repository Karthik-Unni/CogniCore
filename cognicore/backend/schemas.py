from typing import Literal

from pydantic import Field, JsonValue

from cognicore.contracts import (
    Action,
    Contract,
    Identifier,
    Position,
    Text,
    Unit,
    WorldDefinition,
    WorldEvent,
    WorldView,
)
from cognicore.memory.memory_types import MemoryType
from cognicore.rumors.rumor_system import Rumor
from cognicore.state import CharacterDefinition


class CreateWorld(Contract):
    definition: WorldDefinition
    characters: list[CharacterDefinition] = Field(default_factory=list, max_length=256)


class Revision(Contract):
    expected_revision: int | None = Field(default=None, ge=1)


class ActionRequest(Revision):
    actor_id: Identifier
    action: Action


class InteractionRequest(Revision):
    actor_id: Identifier
    target_id: Identifier
    message: Text


class EventRequest(Revision):
    event: WorldEvent


class TickRequest(Revision):
    count: int = Field(default=1, ge=1, le=100)


class MemoryRequest(Revision):
    content: Text
    memory_type: MemoryType = MemoryType.EPISODIC
    importance: int = Field(default=3, ge=1, le=10)
    secrecy_level: Unit = 0.5
    expose_penalty: Unit = 0.5


class RumorRequest(Revision):
    rumor: Rumor


class StatePatch(Revision):
    flags: dict[str, JsonValue] | None = Field(default=None, max_length=64)
    positions: dict[Identifier, Position] = Field(default_factory=dict, max_length=256)


class MutationResponse(Contract):
    state: WorldView


class MemoryView(Contract):
    id: str
    content: str
    memory_type: MemoryType
    importance: int
    timestamp: float


class KnowledgeView(Contract):
    character_id: str
    rumors: list[dict[str, str | float | int]]


class RelationshipEdge(Contract):
    source: str
    target: str
    metrics: dict[str, float]


class SocketAuth(Contract):
    type: Literal["auth"]
    token: str = Field(min_length=1, max_length=1024)
    after: int | None = Field(default=None, ge=0)
