"""Read-only phase-one diagnostics; uses temporary databases and no providers."""
import gc
import json
import tempfile
from pathlib import Path

from cognicore import Character, Goal, MemoryType, SQLiteVectorStore, World, SimulationOrchestrator
from cognicore.memory.manager import MemoryManager


def main():
    findings = {}
    with tempfile.TemporaryDirectory() as directory:
        store = SQLiteVectorStore(str(Path(directory) / "probe.db"))
        character = Character("empty", "Empty", {}, [], store)
        try:
            character.act({})
        except Exception as exc:
            findings["empty_goals"] = type(exc).__name__

        memory = MemoryManager("memory", store)
        memory.add_memory("A recent event", MemoryType.SHORT_TERM, timestamp=1)
        memory.consolidate_memories(timestamp=2)
        findings["cache_after_consolidation"] = len(memory.get_short_term_memories())
        findings["cache_after_reopening"] = len(MemoryManager("memory", store).get_short_term_memories())

        a = Character("a", "A", {}, [Goal(id="idle", description="Wait")], store)
        b = Character("b", "B", {}, [Goal(id="idle", description="Wait")], store)
        a.relationships.update_metric("b", "trust", 1)
        secret = a.memory.add_secret("A fictional secret", 0.1, 0.1, 0, [])
        simulation = SimulationOrchestrator(World())
        simulation.register_character(a)
        simulation.register_character(b)
        simulation._resolve_conversation(a, b)
        findings["persisted_secret_exposed_to"] = a.memory.get_secrets()[0].metadata["exposed_to"]
        simulation._resolve_conversation(a, b)
        findings["duplicate_secret_copies"] = len([
            m for m in b.memory.get_secrets()
            if m.metadata.get("original_secret_id") == secret.id
        ])
        try:
            SQLiteVectorStore(":memory:").query_memories("a", "hello")
        except Exception as exc:
            findings["in_memory_store"] = f"{type(exc).__name__}: {exc}"
        gc.collect()
    print(json.dumps(findings, indent=2))


if __name__ == "__main__":
    main()
