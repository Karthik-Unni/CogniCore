"""Authoritative action validation, social mechanics and world-owned simulation time."""

from cognicore.contracts import Action, ActionResult, CharacterView, Position, WorldEvent, WorldView
from cognicore.memory.memory_types import MemoryType
from cognicore.secrets.secret_system import SecretSystem


class InvalidAction(ValueError):
    pass


class SimulationOrchestrator:
    def __init__(self, world):
        self.world = world
        self.agents = {}
        self.tick = 0
        self.revision = 0
        self.rng = world.rng

    def register_character(self, character, location=None, position=None):
        if character.id in self.agents:
            raise ValueError("duplicate character ID")
        if (
            self.agents
            and character.vector_store is not next(iter(self.agents.values())).vector_store
        ):
            raise ValueError("characters in one simulation must share a memory store")
        location = location or self.world.definition.default_location or self.world.locations[0]
        if location not in self.world.locations:
            raise ValueError("unknown location")
        pos = Position.model_validate(position or {})
        self.world.place_agent(character.id, location)
        self.world.positions[character.id] = pos
        self.agents[character.id] = character

    def validate_action(self, actor_id, action):
        action = Action.model_validate(action)
        if actor_id not in self.agents:
            raise InvalidAction("unknown actor")
        definition = self.world.definition.actions.get(action.type)
        if definition is None:
            raise InvalidAction("action is not enabled")
        location = self.world.agent_placements[actor_id]
        kind, target = definition.target_kind, action.target
        if kind == "none" and target:
            raise InvalidAction("action does not accept a target")
        if kind == "location":
            if target not in self.world.locations or (definition.nearby and target != location):
                raise InvalidAction("invalid or unreachable location")
        if kind == "character":
            if target not in self.agents or target == actor_id:
                raise InvalidAction("invalid character target")
            if definition.nearby and self.world.agent_placements[target] != location:
                raise InvalidAction("target is not nearby")
        if kind == "object":
            obj = self.world.objects.get(target)
            if obj is None or (definition.nearby and obj.location != location):
                raise InvalidAction("object is not reachable")
        return action

    def submit_action(self, actor_id, action):
        action = self.validate_action(actor_id, action)
        actor = self.agents[actor_id]
        definition = self.world.definition.actions[action.type]
        if action.type == "MOVE":
            self.world.move_agent(actor_id, action.target)
        elif action.type == "TALK":
            self._resolve_conversation(actor, self.agents[action.target])
        elif action.type == "SEARCH":
            for clue in self.world.get_clues_at(action.target):
                if actor_id not in clue["found_by"] and self.rng.random() > clue["secrecy"]:
                    clue["found_by"].append(actor_id)
                    actor.memory.add_memory(
                        clue["description"],
                        MemoryType.EPISODIC,
                        timestamp=self.tick,
                        related_entities=[clue["owner"]],
                    )
        actor.emotions.update_batch(definition.emotions)
        if definition.target_kind == "character":
            actor.relationships.update_batch(action.target, definition.relationships)
        actor.last_action = action.model_dump()
        actor.memory.add_memory(
            f"{action.type} {action.target}".strip(),
            MemoryType.SHORT_TERM,
            timestamp=self.tick,
            related_entities=[action.target] if action.target else [],
        )
        self.world.log_event({"type": action.type, "actor": actor_id, "target": action.target})
        return ActionResult(accepted=True, actor_id=actor_id, action=action)

    def _resolve_action(self, agent_id, action):
        return self.submit_action(agent_id, action)

    def step(self):
        self._broadcast_local_observations()
        proposals = {}
        for key, agent in self.agents.items():
            state = self.world.get_world_state(key)
            state["current_time"] = self.tick
            proposals[key] = agent.act(state)
        for key, proposal in proposals.items():
            try:
                self.validate_action(key, proposal)
            except ValueError:
                proposal = Action(type="IDLE")
            self.submit_action(key, proposal)
        for agent in self.agents.values():
            agent.reflect(self.tick)
            agent.emotions.tick()
        self.tick += 1

    def _broadcast_local_observations(self):
        for key, observer in self.agents.items():
            location = self.world.agent_placements[key]
            for other_id in self.world.get_agents_at(location):
                if other_id != key:
                    other = self.agents[other_id]
                    if other.last_action.get("type") == "MOVE":
                        observer.memory.add_memory(
                            f"{other.name} is at {location}.",
                            MemoryType.SHORT_TERM,
                            timestamp=self.tick,
                            related_entities=[other_id],
                        )

    def submit_event(self, event):
        event = WorldEvent.model_validate(event)
        definition = self.world.definition.events.get(event.type)
        if definition is None:
            raise ValueError("event is not defined")
        if len(set(event.targets)) != len(event.targets) or any(
            t not in self.agents for t in event.targets
        ):
            raise ValueError("invalid event targets")
        if event.source is not None and event.source not in self.agents:
            raise ValueError("unknown event source")
        if definition.relationships and event.source is None:
            raise ValueError("relationship event requires source")
        # All references are checked before any effect is applied.
        for key in event.targets:
            agent = self.agents[key]
            effects = {
                k: max(-1, min(1, v * event.severity)) for k, v in definition.emotions.items()
            }
            agent.memory.add_memory(
                event.description,
                MemoryType.EPISODIC,
                emotional_impact=effects,
                timestamp=self.tick,
                related_entities=[event.source] if event.source else [],
            )
            agent.emotions.update_batch(effects)
            if event.source and event.source != key:
                agent.relationships.update_batch(
                    event.source,
                    {k: v * event.severity for k, v in definition.relationships.items()},
                )
        self.world.log_event({"type": event.type, "targets": event.targets})

    def _share_secret(self, speaker, listener, secret, subject):
        original = secret.metadata.get("original_secret_id", secret.id)
        if listener.id in secret.metadata.get("exposed_to", []):
            return False
        known = any(
            m.id == original or m.metadata.get("original_secret_id") == original
            for m in listener.memory.get_secrets()
        )
        if known:
            return False
        meta = dict(secret.metadata)
        meta["exposed_to"] = [*meta.get("exposed_to", []), listener.id]
        with speaker.vector_store.transaction():
            listener.memory.add_memory(
                secret.content,
                MemoryType.SECRET,
                importance=secret.importance,
                timestamp=self.tick,
                related_entities=[subject, speaker.id],
                metadata={
                    "subject": subject,
                    "original_secret_id": original,
                    "secrecy_level": meta.get("secrecy_level", 0.5),
                    "expose_penalty": meta.get("expose_penalty", 0.5),
                    "exposed_to": [],
                },
            )
            speaker.vector_store.update_metadata(secret.id, speaker.id, meta)
        return True

    def _resolve_conversation(self, speaker, listener):
        # This compatibility hook still enforces identity/proximity before applying effects.
        self.validate_action(speaker.id, Action(type="TALK", target=listener.id))
        rumors = speaker.rumors.get_rumors_to_share()
        if rumors:
            chosen = self.rng.choice(rumors)
            rumor = chosen.mutate(
                speaker.personality.get("honesty", 0.5),
                speaker.emotions.get_state().get("suspicion", 0.1),
                rng=self.rng,
            )
            trust = listener.relationships.get_relationship(speaker.id)["trust"]
            if listener.rumors.hear_rumor(rumor, speaker.id, trust, rng=self.rng):
                listener.memory.add_memory(
                    f"{speaker.name} said: {rumor.content}",
                    MemoryType.SOCIAL,
                    timestamp=self.tick,
                    related_entities=[speaker.id],
                )
        for secret in speaker.memory.get_secrets():
            subject = secret.metadata.get("subject", speaker.id)
            if subject == speaker.id:
                relation = speaker.relationships.get_relationship(listener.id)
                allowed = SecretSystem.should_reveal_own_secret(
                    secret,
                    listener.id,
                    relation["trust"],
                    relation["friendship"],
                    speaker.emotions.get_state(),
                )
            else:
                allowed = subject != listener.id and SecretSystem.should_expose_others_secret(
                    secret,
                    subject,
                    listener.id,
                    speaker.relationships.get_relationship(subject),
                    speaker.relationships.get_relationship(listener.id),
                )
            if allowed and self._share_secret(speaker, listener, secret, subject):
                listener.relationships.process_social_event(speaker.id, "shared_secret")
                break
        speaker.relationships.process_social_event(listener.id, "cooperated")
        listener.relationships.process_social_event(speaker.id, "cooperated")
        speaker.memory.add_memory(
            f"I spoke with {listener.name}.",
            MemoryType.SOCIAL,
            timestamp=self.tick,
            related_entities=[listener.id],
        )
        listener.memory.add_memory(
            f"I spoke with {speaker.name}.",
            MemoryType.SOCIAL,
            timestamp=self.tick,
            related_entities=[speaker.id],
        )

    def public_view(self):
        return WorldView(
            id=self.world.id,
            name=self.world.definition.name,
            tick=self.tick,
            revision=self.revision,
            locations=self.world.locations,
            objects=list(self.world.objects.values()),
            characters=[
                CharacterView(
                    id=a.id,
                    name=a.name,
                    role=str(a.metadata.get("role", "Character")),
                    location=self.world.agent_placements[a.id],
                    position=self.world.positions[a.id],
                    emotions=a.emotions.get_state(),
                )
                for a in self.agents.values()
            ],
        )
