"""Memory lifecycle over the existing SQLite retrieval implementation."""

from copy import deepcopy

from cognicore.memory.memory_types import Memory, MemoryType


class MemoryManager:
    def __init__(self, agent_id, vector_store, max_short_term=10):
        if not 1 <= max_short_term <= 1000:
            raise ValueError("max_short_term must be between 1 and 1000")
        self.agent_id = agent_id
        self.vector_store = vector_store
        self.max_short_term = max_short_term
        self.short_term_cache = []
        self._load_short_term()

    @staticmethod
    def from_record(row):
        return Memory(
            id=row["id"],
            agent_id=row["agent_id"],
            memory_type=row["metadata"].get("memory_type", "long_term"),
            content=row["content"],
            importance=row["importance"],
            emotional_impact=row["emotional_impact"],
            timestamp=row["timestamp"],
            related_entities=row["tags"],
            metadata=row["metadata"],
            confidence=row["metadata"].get("confidence", 1.0),
        )

    def _load_short_term(self):
        rows = self.vector_store.list_memories(
            self.agent_id, "short_term", self.max_short_term, active_only=True
        )
        self.short_term_cache = [self.from_record(row) for row in rows]

    def add_memory(
        self,
        content,
        memory_type,
        importance=1,
        emotional_impact=None,
        timestamp=0.0,
        related_entities=None,
        metadata=None,
    ):
        meta = deepcopy(metadata or {})
        meta["memory_type"] = MemoryType(memory_type).value
        memory = Memory(
            agent_id=self.agent_id,
            memory_type=memory_type,
            content=content,
            importance=importance,
            emotional_impact=emotional_impact or {},
            timestamp=timestamp,
            related_entities=related_entities or [],
            metadata=meta,
            confidence=meta.get("confidence", 1.0),
        )
        self.vector_store.add_memory(
            memory.id,
            self.agent_id,
            memory.content,
            memory.importance,
            memory.emotional_impact,
            timestamp,
            memory.related_entities,
            meta,
        )
        if memory.memory_type == MemoryType.SHORT_TERM:
            self._load_short_term()
        return memory

    def query_memories(self, query, k=5):
        return [
            self.from_record(r) for r in self.vector_store.query_memories(self.agent_id, query, k)
        ]

    def get_short_term_memories(self):
        return [m.model_copy(deep=True) for m in self.short_term_cache]

    def add_secret(self, content, secrecy_level, expose_penalty, timestamp, related_entities):
        if not 0 <= secrecy_level <= 1 or not 0 <= expose_penalty <= 1:
            raise ValueError("secret thresholds must be between 0 and 1")
        return self.add_memory(
            content,
            MemoryType.SECRET,
            importance=8,
            timestamp=timestamp,
            related_entities=related_entities,
            metadata={
                "secrecy_level": secrecy_level,
                "expose_penalty": expose_penalty,
                "exposed_to": [],
                "subject": self.agent_id,
            },
        )

    def get_secrets(self):
        return [
            self.from_record(r) for r in self.vector_store.list_memories(self.agent_id, "secret")
        ]

    def consolidate_memories(self, llm_client=None, timestamp=0.0):
        if not self.short_term_cache:
            return
        sources = [
            self.from_record(row)
            for row in self.vector_store.list_memories(
                self.agent_id, "short_term", active_only=True
            )
        ]
        contents = [m.content for m in sources]
        if llm_client and llm_client.provider != "mock":
            summary = llm_client.generate("\n".join(contents), "Summarize these events concisely.")
        else:
            summary = "Summary: " + "; ".join(contents)
        keys = {key for m in sources for key in m.emotional_impact}
        emotions = {
            key: sum(m.emotional_impact.get(key, 0) for m in sources) / len(sources) for key in keys
        }
        with self.vector_store.transaction():
            combined = self.add_memory(
                summary[:8000],
                MemoryType.LONG_TERM,
                importance=max(m.importance for m in sources),
                emotional_impact=emotions,
                timestamp=timestamp,
                related_entities=sorted({e for m in sources for e in m.related_entities}),
                metadata={"source_ids": [m.id for m in sources]},
            )
            # Archive evicted entries too, so they cannot return after restart.
            for row in self.vector_store.list_memories(
                self.agent_id, "short_term", active_only=True
            ):
                meta = {**row["metadata"], "consolidated": True, "consolidated_into": combined.id}
                self.vector_store.update_metadata(row["id"], self.agent_id, meta)
        self._load_short_term()
