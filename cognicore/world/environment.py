"""Configurable world state; World() retains the original location preset."""

from copy import deepcopy
from random import Random

from cognicore.contracts import Position, WorldDefinition


class World:
    def __init__(self, definition=None):
        if definition is None:
            from cognicore.compat import legacy_world_definition

            definition = legacy_world_definition()
        self.definition = WorldDefinition.model_validate(definition).model_copy(deep=True)
        self.locations = list(self.definition.locations)
        self.agent_placements = {}
        self.positions = {}
        self.objects = {obj.id: obj.model_copy(deep=True) for obj in self.definition.objects}
        self.clues = {loc: [] for loc in self.locations}
        self.flags = {}
        self.murder_discovered = False  # Legacy adapter state, not used by the generic planner.
        self.victim_id = None
        self.killer_id = None
        self.event_log = []
        self.rng = Random(self.definition.seed)

    @property
    def id(self):
        return self.definition.id

    def place_agent(self, agent_id, location):
        if location not in self.locations:
            raise ValueError("unknown location")
        self.agent_placements[agent_id] = location
        self.positions.setdefault(agent_id, Position())

    def move_agent(self, agent_id, target_location):
        if agent_id not in self.agent_placements or target_location not in self.locations:
            return False
        old = self.agent_placements[agent_id]
        self.agent_placements[agent_id] = target_location
        self.positions[agent_id] = Position()
        self.log_event(
            {
                "type": "MOVE",
                "agent_id": agent_id,
                "from": old,
                "to": target_location,
                "description": f"{agent_id} moved to {target_location}.",
            }
        )
        return True

    def add_clue(self, location, clue_id, name, description, associated_agent_id, secrecy=0.5):
        if location not in self.locations or not 0 <= secrecy <= 1:
            raise ValueError("invalid clue")
        self.clues[location].append(
            {
                "id": clue_id,
                "name": name,
                "description": description,
                "owner": associated_agent_id,
                "secrecy": secrecy,
                "found_by": [],
            }
        )

    def get_clues_at(self, location):
        return self.clues.get(location, [])

    def get_agents_at(self, location):
        return [key for key, value in self.agent_placements.items() if value == location]

    def log_event(self, event):
        self.event_log.append(deepcopy(event))
        self.event_log = self.event_log[-100:]

    def get_world_state(self, agent_id=None):
        state = {
            "locations": self.locations,
            "agent_positions": self.agent_placements,
            "positions": {key: value.model_dump() for key, value in self.positions.items()},
            "objects": {key: value.model_dump() for key, value in self.objects.items()},
            "flags": self.flags,
            "murder_discovered": self.murder_discovered,
            "victim": self.victim_id,
            "event_log": self.event_log,
            "available_actions": list(self.definition.actions),
        }
        if agent_id is not None:
            location = self.agent_placements.get(agent_id)
            state.update(
                current_location=location,
                nearby_npcs=[key for key in self.get_agents_at(location) if key != agent_id],
            )
        return deepcopy(state)
