# SDK quick start

Install from the checkout with `python -m pip install -e .`. The core package does not require FastAPI or paid-provider SDKs. Use the contributor setup guides for a reproducible Python 3.13 test environment.

```python
from cognicore import (CharacterDefinition, SimulationOrchestrator, SQLiteVectorStore,
                       World, WorldDefinition, WorldRepository)
from cognicore.contracts import EventDefinition, WorldEvent

with SQLiteVectorStore(":memory:") as store:
    world = World(WorldDefinition(id="first-world", events={
        "storm": EventDefinition(emotions={"fear": 0.3})
    }))
    sim = SimulationOrchestrator(world)
    sim.register_character(CharacterDefinition(id="mira", name="Mira").build(store))
    sim.submit_event(WorldEvent(type="storm", description="A storm approached.", targets=["mira"]))
    sim.step()
    repository = WorldRepository(".data/quickstart")
    repository.commit(sim, store, expected_revision=0, kind="created")
    print(repository.load("first-world").tick)
```

This creates a durable world once. Repeating creation with the same ID correctly raises a revision conflict; resume it instead of overwriting it. Use `restore(repository.load("first-world"))` to get a simulation and memory store, and close the returned store when finished. `repository.mutate` owns restore/apply/commit/close for transactional operations. Never use a different store per character inside one simulation.

`CharacterDefinition` validates configuration; direct legacy constructors currently have weaker validation and are a backlog target. Configure `Goal(action=Action(...))` for autonomous actions. `World()` without a definition retains legacy locations; explicit definitions are recommended for new applications. Emotions, goals and rumors are modeled rules, not a claim of human cognition.

Use `Character.memory.query_memories` for TF-IDF retrieval; short-term, long-term, episodic, social and secret memories are distinct types. `public_view()` intentionally omits private knowledge; `get_agent_state()` is an internal/debug API, not a safe player DTO.

For actual API-driven social behavior and restart verification, run [the backend example](../examples/backend_demo.py) using [the integration guide](BACKEND_INTEGRATION.md). See [migration notes](MIGRATION_0_2.md) for v0.1 compatibility and snapshot limitations.
