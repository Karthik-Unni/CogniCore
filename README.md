# CogniCore

**Persistent character intelligence for games, simulations and interactive applications.**

CogniCore gives Python applications reusable memory, emotion, relationship, goal, rumor and secret mechanics. Its authenticated runtime lets independent clients use the same intelligence engine over HTTP and WebSockets. It works offline without model API keys.

Maintained by **Karthik Unnikrishnan** · [MIT](LICENSE) · **SWoC 2027** project (Project Admin: Karthik Unnikrishnan).

## Three products, one authoritative engine

| Product | Available today | Next direction |
|---|---|---|
| **SDK** | Configurable characters/worlds; emotions, relationships, memories, goals, rumors, secrets; validated snapshots | Stronger direct-SDK validation, configurable policies, retrieval and provider interfaces |
| **Runtime** | FastAPI, actor/world authorization, atomic SQLite persistence, recoverable WebSockets, offline API example | Clients, scheduling, authentication lifecycle, observability and operational reliability |
| **Showcase** | Legacy standalone Ravenwood Inn browser prototype | Original cinematic investigation game and authorized developer playground using the Python runtime |

The showcase is **not integrated yet**. The legacy browser demo has documented security and integration concerns and must not be publicly deployed. No JavaScript copy of the intelligence engine will be added to the new showcase.

## Try the SDK

From a clone, use a maintained Python interpreter. The reproducible contributor environment targets **Python 3.13**; package metadata currently supports Python >=3.10.

```bash
python -m pip install -e .
```

```python
from cognicore import CharacterDefinition, SimulationOrchestrator, SQLiteVectorStore, World, WorldDefinition

with SQLiteVectorStore(":memory:") as memory:
    simulation = SimulationOrchestrator(World(WorldDefinition(id="harbor")))
    mira = CharacterDefinition(id="mira", name="Mira", personality={"honesty": 0.9}).build(memory)
    simulation.register_character(mira)
    mira.observe("A visitor offered to help at the dock.")
    simulation.step()
    print(simulation.public_view().model_dump())
```

Empty goals select IDLE. Configure explicit actions for autonomous behavior; descriptions alone do not imply mystery-game rules. See the [SDK quick start](docs/SDK_QUICKSTART.md), [migration guide](docs/MIGRATION_0_2.md) and [architecture](docs/ARCHITECTURE.md).

## Connect an application

Install backend support with `python -m pip install -e ".[backend]"`. Set a randomly generated `COGNICORE_ADMIN_TOKEN` of at least 32 characters in the **server environment**, then run:

```bash
python -m uvicorn cognicore.backend.app:create_app --factory --host 127.0.0.1 --port 8000 --ws-max-size 4096 --limit-concurrency 64
```

Open `/docs` for the typed HTTP contract. `/v1/worlds/{id}/stream` provides authenticated public state updates with replay/resync. Admin tokens belong in trusted administration tools, never browser bundles. Player tokens bind to one world and character. See the [backend integration guide](docs/BACKEND_INTEGRATION.md).

`examples/backend_demo.py seed` exercises three NPCs plus a player through the API. Restart the backend with the same storage directory, then run `examples/backend_demo.py verify`. This demonstrates actual emotions, relationships, memory, rumors and secret-sharing rules; it does not generate an NPC dialogue response.

## Develop and contribute

Start with [CONTRIBUTING](CONTRIBUTING.md), [Windows setup](docs/development/WINDOWS.md), [Linux setup](docs/development/LINUX.md) and [testing](docs/development/TESTING.md). The [roadmap](ROADMAP.md) and [SWoC backlog](docs/swoc/README.md) distinguish available tasks from dependency-blocked work.

For SWoC27, comment on an available issue with a brief approach and wait for assignment. Normally hold one active issue. Submit focused, tested changes; AI assistance is allowed when you understand and take responsibility for the result. Karthik retains final architecture, review and merge authority.

Eligible merged program PRs require **SWoC27** and **exactly one** of **Easy**, **Medium**, **Hard**. Issue labels do not automatically transfer to PRs or establish eligibility. See [participation guidelines](docs/swoc/PARTICIPATION.md).

## Current maturity and limits

The current baseline at `ded001c` was reverified: **58 tests pass**, **87% statement coverage**, with successful existing GitHub backend CI. The frontend builds and lints, but its inline script is not meaningfully covered by that lint configuration. See the [current assessment](docs/swoc/ASSESSMENT.md), rather than treating test counts as a production guarantee.

Current limits include static token provisioning, no production rate limiter, whole-snapshot persistence with a 16 MB cap, growing archived memories, location-level movement validation, no client SDKs and no live-tested paid providers. The legacy frontend has outstanding development dependency findings. [ROADMAP](ROADMAP.md) defines the release gates.

## Project links and policies

- [Code of Conduct](CODE_OF_CONDUCT.md), [private security reporting](SECURITY.md), [changelog](CHANGELOG.md).
- [Maintainer workflow](docs/maintainers/WORKFLOW.md) and [review checklist](docs/maintainers/REVIEW.md).
- [Phase 1 assessment](docs/COGNICORE_2_ASSESSMENT.md) and [Phase 2 report](docs/PHASE2_REPORT.md) remain historical engineering records.
- CogniCore is also listed as an [AI agent skill on Agensi](https://www.agensi.io/skills/cognicore-ai-character-agent-simulator), supporting compatible coding agents. This listing is separate from the SDK/runtime installation.

Copyright (c) 2026 Karthik Unnikrishnan. The repository is MIT-licensed; third-party skill, dependency and future asset notices retain their own terms.
