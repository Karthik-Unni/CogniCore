from enum import Enum
from typing import Any, Dict, List
from uuid import uuid4

from pydantic import Field

from cognicore.contracts import Contract, Emotion, SignedUnit, Text


class MemoryType(str, Enum):
    SHORT_TERM = "short_term"
    LONG_TERM = "long_term"
    EPISODIC = "episodic"
    SOCIAL = "social"
    SECRET = "secret"


class Memory(Contract):
    """
    Representation of a single character memory node.
    """

    id: str = Field(default_factory=lambda: str(uuid4()))
    agent_id: str
    memory_type: MemoryType
    content: Text
    importance: int = Field(default=1, ge=1, le=10)
    emotional_impact: Dict[Emotion, SignedUnit] = Field(
        default_factory=lambda: {
            "anger": 0.0,
            "fear": 0.0,
            "suspicion": 0.0,
            "happiness": 0.0,
            "trust": 0.0,
            "guilt": 0.0,
            "confidence": 0.0,
        }
    )
    timestamp: float = Field(ge=0)
    related_entities: List[str] = Field(default_factory=list)  # NPC names, objects, locations
    confidence: float = Field(default=1.0, ge=0, le=1)
    metadata: Dict[str, Any] = Field(default_factory=dict)
