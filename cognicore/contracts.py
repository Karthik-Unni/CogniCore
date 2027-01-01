"""Engine contracts shared by persistence and transport adapters, without renderer types."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue, model_validator

Identifier = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")]
Label = Annotated[str, Field(min_length=1, max_length=120)]
Text = Annotated[str, Field(min_length=1, max_length=8000)]
Unit = Annotated[float, Field(ge=0, le=1)]
SignedUnit = Annotated[float, Field(ge=-1, le=1)]
Emotion = Literal["anger", "fear", "suspicion", "happiness", "trust", "guilt", "confidence"]
Metric = Literal["trust", "respect", "fear", "friendship", "rivalry", "loyalty"]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, validate_assignment=True)


class Position(Contract):
    x: float = Field(default=0, ge=-1e6, le=1e6)
    y: float = Field(default=0, ge=-1e6, le=1e6)
    z: float = Field(default=0, ge=-1e6, le=1e6)


class Action(Contract):
    type: str = Field(pattern=r"^[A-Z_]{1,32}$")
    target: str = Field(default="", max_length=120)
    metadata: dict[str, JsonValue] = Field(default_factory=dict, max_length=16)


class ActionDefinition(Contract):
    target_kind: Literal["none", "location", "character", "object"] = "none"
    nearby: bool = True
    emotions: dict[Emotion, SignedUnit] = Field(default_factory=dict)
    relationships: dict[Metric, SignedUnit] = Field(default_factory=dict)


def default_actions():
    return {
        "IDLE": ActionDefinition(),
        "MOVE": ActionDefinition(target_kind="location", nearby=False),
        "TALK": ActionDefinition(target_kind="character"),
        "SEARCH": ActionDefinition(target_kind="location"),
        "ACCUSE": ActionDefinition(target_kind="character", emotions={"anger": 0.25}),
        "INTERACT": ActionDefinition(target_kind="object"),
    }


class EventDefinition(Contract):
    emotions: dict[Emotion, SignedUnit] = Field(default_factory=dict)
    relationships: dict[Metric, SignedUnit] = Field(default_factory=dict)


class WorldObject(Contract):
    id: Identifier
    name: Label
    location: Label
    position: Position = Field(default_factory=Position)
    properties: dict[str, JsonValue] = Field(default_factory=dict, max_length=32)


class WorldDefinition(Contract):
    id: Identifier = "default"
    name: Label = "World"
    locations: list[Label] = Field(default_factory=lambda: ["hub"], min_length=1, max_length=256)
    default_location: str | None = None
    objects: list[WorldObject] = Field(default_factory=list, max_length=1000)
    actions: dict[str, ActionDefinition] = Field(default_factory=default_actions, max_length=64)
    events: dict[Identifier, EventDefinition] = Field(default_factory=dict, max_length=128)
    seed: int = Field(default=0, ge=0, le=2**63 - 1)

    @model_validator(mode="after")
    def references(self):
        if len(set(self.locations)) != len(self.locations):
            raise ValueError("locations must be unique")
        if self.default_location is not None and self.default_location not in self.locations:
            raise ValueError("unknown default location")
        if len({obj.id for obj in self.objects}) != len(self.objects):
            raise ValueError("object IDs must be unique")
        if any(obj.location not in self.locations for obj in self.objects):
            raise ValueError("object location is not defined")
        if "IDLE" not in self.actions or self.actions["IDLE"].target_kind != "none":
            raise ValueError("IDLE action is required with target_kind=none")
        reserved = default_actions()
        for name, action in self.actions.items():
            Action(type=name)
            if name in reserved and action.target_kind != reserved[name].target_kind:
                raise ValueError("built-in action target kinds cannot be redefined")
            if action.relationships and action.target_kind != "character":
                raise ValueError("relationship effects require a character target")
        return self


class WorldEvent(Contract):
    type: Identifier
    description: Text
    targets: list[Identifier] = Field(min_length=1, max_length=256)
    source: Identifier | None = None
    severity: float = Field(default=1, ge=0, le=2)


class ActionResult(Contract):
    accepted: bool
    actor_id: str
    action: Action
    reason: str = ""


class CharacterView(Contract):
    id: str
    name: str
    role: str
    location: str | None
    position: Position
    emotions: dict[Emotion, Unit]


class WorldView(Contract):
    id: str
    name: str
    tick: int
    revision: int
    locations: list[str]
    characters: list[CharacterView]
    objects: list[WorldObject]


class Update(Contract):
    protocol_version: Literal[1] = 1
    world_id: str
    sequence: int
    type: str
    state: WorldView


class StreamFrame(Contract):
    protocol_version: Literal[1] = 1
    type: Literal["snapshot", "update", "resync", "ready", "pong"]
    sequence: int
    state: WorldView | None = None
    update: Update | None = None
