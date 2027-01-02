# CogniCore product architecture

Python remains authoritative for character identity, emotions, relationships, memory, goals, knowledge and consequential actions. The existing SDK and runtime are the foundation; replace the legacy browser simulation through an isolated client, not a rewrite of functioning Python subsystems.

```mermaid
flowchart LR
  Clients[Three.js / Unity / Godot / Unreal / Python] --> Transport[Typed HTTP commands + WebSocket recovery]
  Transport --> Runtime[FastAPI authorization and validation]
  Runtime --> Engine[Python character intelligence]
  Engine --> Store[Atomic SQLite snapshots and bounded update history]
  Store --> Projection[Authorized public projections]
  Projection --> Clients
  Admin[Explicit local developer tools] --> Runtime
```

## Current boundaries

| Layer | Current implementation | Contract to preserve |
|---|---|---|
| SDK | `cognicore/agents`, emotions, relationships, memory, planning, rumors and secrets | Offline operation; validated action execution; explicit configuration |
| Simulation | `simulation/orchestrator.py`, `world/environment.py`, `contracts.py` | One logical tick owner; no hidden frontend intelligence |
| State | `state.py`, `persistence.py` | Version-one data-only snapshots; RNG/tick restoration; compare-and-swap revisions; atomic snapshot/update writes |
| Runtime | `backend/app.py`, `backend/schemas.py` | World/actor authorization; typed responses; player/private separation |
| Client contract | [OpenAPI](api/openapi.json), [stream frames](api/stream-frame.schema.json), [stream authentication](api/stream-auth.schema.json) | Auth-first stream frame; sequence-based replay/resync; mutation success only after commit |
| Showcase | Legacy `demo/frontend` only | Future separate `showcase/`; legacy remains undeployed |

The HTTP interaction endpoint currently stores observations and executes social behavior; it does not generate NPC replies. The bounded update log is recovery infrastructure, not full event sourcing. Rendering interpolation and camera/input state may be local; trust, memory, secret decisions and progression may not be fabricated locally.

## Proposed extension contracts

The [issue manifest](swoc/issues.json) defines the work, not completed features. Land interfaces before dependents: planner protocol → eligibility/schedules; repository errors → typed API errors; migrations → new persisted policies; generated client types → transport → public store; asset manifest → loaders → animation. World and principal scope must be carried explicitly across every client cache.

Repository exceptions must preserve the existing `Conflict` import. Snapshot migration must retain frozen v1 fixtures and explicitly reject unknown versions. Named-slot restores create a new live revision rather than rewinding stream cursors. Idempotency records must share the mutation transaction. A scheduler initially supports one process owner; distributed coordination is a separate release decision.

The public store holds only player-safe DTOs. The developer inspector has a separate route, authorization and private cache, cleared on exit/expiry/world change. Browser tokens are short-lived playtest credentials in memory; administrator and provider credentials never enter the ordinary client bundle. No arbitrary provider proxy is permitted.

## Proposed graphics stack and evidence

Registry metadata was refreshed and the following exact set passed `npm install --package-lock-only --ignore-scripts --strict-peer-deps` in an ignored temporary directory. It was **not installed into the application**, rendered, or approved for production solely by this check.

| Purpose | Verified candidate |
|---|---|
| UI | React / React DOM 19.3.1 |
| Renderer | Three.js 0.188.0; React Three Fiber 9.8.2; Drei 10.7.9 |
| Physics | @react-three/rapier 2.2.0 |
| Transitions / state | GSAP 3.15.1; Zustand 5.1.1 |
| Build | Vite 8.4.6 |
| Optional effects | postprocessing 6.39.7; @react-three/postprocessing 3.2.4 |

The refreshed postprocessing range includes Three r188; the historical Phase 1 incompatibility concerned an earlier version and remains a historical record. Pin reviewed dependencies and commit a new showcase lockfile only in FE-01. Check each package's actual license; GSAP's custom license requires review rather than assuming MIT. No paid service is required by this architecture.

Use one Canvas, DOM overlays for accessible UI, frame-loop refs for high-frequency visuals, scoped Zustand selectors, shared immutable assets, skeleton-safe clones and explicit disposal ownership. Evaluate instancing, LOD, Meshopt/Draco/KTX2 and BVH acceleration only against measured scenes and compatible loaders. Avoid adding every optimization library at scaffold time. Optional postprocessing must fit measured low/medium/high budgets.

The installed Game Studio and project Three.js skills guide implementation and browser playtesting. Their examples must be checked against pinned versions. Preserve their MIT notices. Use original or individually verified licensed assets; Quaternius, Poly Haven and Kenney are candidate sources, not blanket permission for every file, logo or linked third-party asset.

## Deliberate limits

No architecture decision here authorizes deployment, paid calls, a release, branch-protection changes or a full game implementation. SQLite remains appropriate for local development and bounded single-host workloads until profiling demonstrates otherwise. Do not introduce a database service, message broker, vector service or microservice split without evidence and maintainer review.
