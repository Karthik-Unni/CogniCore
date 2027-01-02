from pydantic import Field, JsonValue

from cognicore.contracts import Action, Contract, Identifier, Text


def read_path(path, world, agent):
    """Read a declarative dotted path; no expressions, imports or eval."""
    value = {"world": world, "agent": agent}
    for part in path.split("."):
        value = value.get(part) if isinstance(value, dict) else None
    return value


def diagnose_goal_conditions(goal, world, agent):
    """Report missing paths in goal conditions and completion without mutation."""
    diagnostics = []

    for path in (*goal.conditions, *goal.completion):
        value = {"world": world, "agent": agent}

        for part in path.split("."):
            if not isinstance(value, dict) or part not in value:
                diagnostics.append(
                    {
                        "path": path,
                        "reason": "missing_key",
                    }
                )
                break

            value = value[part]

    return diagnostics


class Goal(Contract):
    id: Identifier
    description: Text
    base_priority: float = Field(default=0.5, ge=0, le=5)
    current_priority: float = Field(default=0.5, ge=0, le=5)
    conditions: dict[str, float] = Field(default_factory=dict, max_length=32)
    completion: dict[str, bool | str | float] = Field(default_factory=dict, max_length=32)
    is_completed: bool = False
    action: Action | None = None
    metadata: dict[str, JsonValue] = Field(default_factory=dict)

    def evaluate_priority(self, world_state, agent_state):
        if self.completion and all(
            read_path(k, world_state, agent_state) == v for k, v in self.completion.items()
        ):
            self.is_completed = True
        score = self.base_priority
        for path, weight in self.conditions.items():
            value = read_path(path, world_state, agent_state)
            if isinstance(value, (int, float)):
                score += value * weight
        self.current_priority = 0 if self.is_completed else max(0, min(5, score))
        return self.current_priority
