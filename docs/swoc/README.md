# SWoC 2027 engineering backlog

This is a reviewed planning backlog, not a claim that its features exist. Wave 1 contains 26 independent tasks; 54 dependent candidates remain local and blocked. Wait for maintainer assignment. The infrastructure PR must be reviewed before assignment.

See [assessment](ASSESSMENT.md), [participation](PARTICIPATION.md), [full specifications](issues.json), [dependencies](DEPENDENCIES.md), [write conflicts](CONFLICTS.md), [verification](VERIFICATION.md) and [maintainer workflow](../maintainers/WORKFLOW.md).

| ID | Task / GitHub issue | Difficulty | Wave | Dependencies | Status |
|---|---|---|---:|---|---|
| SDK-01 | [Validate personality values in direct Character construction](https://github.com/Karthik-Unni/CogniCore/issues/3) | Medium | 1 | None | ready |
| SDK-02 | [Reject invalid emotion updates without partial mutation](https://github.com/Karthik-Unni/CogniCore/issues/4) | Easy | 1 | None | ready |
| SDK-03 | [Validate relationship deltas before creating or updating edges](https://github.com/Karthik-Unni/CogniCore/issues/5) | Easy | 1 | None | ready |
| SDK-04 | [Make memory-store lifecycle and query limits explicit](https://github.com/Karthik-Unni/CogniCore/issues/6) | Easy | 1 | None | ready |
| SDK-05 | [Introduce stable repository exceptions without breaking callers](https://github.com/Karthik-Unni/CogniCore/issues/7) | Medium | 1 | None | ready |
| AI-01 | [Add diagnostics for unresolved goal condition paths](https://github.com/Karthik-Unni/CogniCore/issues/8) | Easy | 1 | None | ready |
| AI-02 | [Define an injectable decision-planner protocol](https://github.com/Karthik-Unni/CogniCore/issues/9) | Medium | 1 | None | ready |
| AI-03 | [Create reproducible offline decision-quality fixtures](https://github.com/Karthik-Unni/CogniCore/issues/10) | Medium | 1 | None | ready |
| MEM-01 | [Add an offline memory-retrieval relevance benchmark](https://github.com/Karthik-Unni/CogniCore/issues/11) | Medium | 1 | None | ready |
| SOC-01 | [Make social-graph export deterministic and cover its edge cases](https://github.com/Karthik-Unni/CogniCore/issues/12) | Easy | 1 | None | ready |
| SOC-02 | [Offer an opt-in rumor credibility policy using fidelity](https://github.com/Karthik-Unni/CogniCore/issues/13) | Hard | 1 | None | ready |
| SOC-03 | [Expose private secret-sharing decision reasons](https://github.com/Karthik-Unni/CogniCore/issues/14) | Medium | 1 | None | ready |
| BACK-01 | [Extract validated runtime settings from the app factory](https://github.com/Karthik-Unni/CogniCore/issues/15) | Medium | 1 | None | ready |
| CLIENT-01 | [Add a small typed Python HTTP client for worlds and commands](https://github.com/Karthik-Unni/CogniCore/issues/16) | Medium | 1 | None | ready |
| CLIENT-02 | [Generate TypeScript types from the published API contracts](https://github.com/Karthik-Unni/CogniCore/issues/17) | Medium | 1 | None | ready |
| BACK-03 | [Cover WebSocket boundary and disconnect recovery cases](https://github.com/Karthik-Unni/CogniCore/issues/18) | Easy | 1 | None | ready |
| SEC-01 | [Remediate legacy frontend development dependency findings](https://github.com/Karthik-Unni/CogniCore/issues/19) | Medium | 1 | None | ready |
| SEC-02 | [Add canary-based credential and private-state log regression tests](https://github.com/Karthik-Unni/CogniCore/issues/20) | Easy | 1 | None | ready |
| REL-01 | [Verify built distributions in an isolated core-only environment](https://github.com/Karthik-Unni/CogniCore/issues/21) | Medium | 1 | None | ready |
| REL-02 | [Expand provider adapter contracts using deterministic fakes](https://github.com/Karthik-Unni/CogniCore/issues/22) | Hard | 1 | None | ready |
| GAME-01 | [Author an original Ravenwood scenario definition fixture](https://github.com/Karthik-Unni/CogniCore/issues/23) | Medium | 1 | None | ready |
| GAME-02 | [Define and validate licensed showcase asset manifests](https://github.com/Karthik-Unni/CogniCore/issues/24) | Medium | 1 | None | ready |
| GAME-03 | [Implement a small deterministic navigation-graph library](https://github.com/Karthik-Unni/CogniCore/issues/25) | Hard | 1 | None | ready |
| PERF-01 | [Add reproducible world persistence benchmarks](https://github.com/Karthik-Unni/CogniCore/issues/26) | Medium | 1 | None | ready |
| DEV-01 | [Add a read-only snapshot inspection command](https://github.com/Karthik-Unni/CogniCore/issues/27) | Medium | 1 | None | ready |
| FE-01 | [Create an isolated typed React Three Fiber showcase shell](https://github.com/Karthik-Unni/CogniCore/issues/28) | Hard | 1 | None | ready |
| SDK-06 | Resolve named personality profiles into validated character definitions | Medium | 2 | SDK-01 | blocked |
| AI-04 | Add opt-in goal-selection hysteresis with persisted selection | Hard | 3 | AI-02, BACK-09 | blocked |
| AI-05 | Select an eligible fallback goal before returning IDLE | Hard | 2 | AI-02, SDK-05 | blocked |
| AI-06 | Add deterministic logical-tick character schedules | Medium | 3 | AI-05 | blocked |
| AI-07 | Persist logical action cooldowns without changing default behavior | Medium | 4 | AI-06, BACK-09 | blocked |
| MEM-02 | Add typed category and entity filters to memory retrieval | Medium | 2 | SDK-04 | blocked |
| MEM-03 | Offer opt-in recency and importance weighting for retrieval | Hard | 3 | MEM-02, MEM-01 | blocked |
| MEM-04 | Record embedding model provenance and reject incompatible comparisons | Hard | 3 | MEM-02, REL-02, BACK-09 | blocked |
| MEM-05 | Consolidate long memory groups without truncating their summaries | Hard | 3 | MEM-02 | blocked |
| MEM-06 | Add dry-run-first memory retention planning | Hard | 4 | MEM-05, BACK-08 | blocked |
| MEM-07 | Cache lexical retrieval indexes with explicit invalidation | Hard | 4 | MEM-03, PERF-01 | blocked |
| SOC-04 | Implement opt-in relationship decay toward configured baselines | Medium | 4 | SDK-03, AI-06, BACK-09 | blocked |
| SOC-05 | Track bounded rumor transmission provenance | Hard | 3 | SOC-02, BACK-09 | blocked |
| SOC-06 | Build bounded conversation context from permitted memories | Medium | 3 | MEM-02 | blocked |
| SOC-07 | Return grounded offline NPC dialogue through player interactions | Hard | 4 | SOC-03, SOC-06, AI-02, BACK-02 | blocked |
| BACK-02 | Standardize typed API error envelopes | Medium | 2 | SDK-05, BACK-01 | blocked |
| BACK-04 | Add configurable token expiry including active streams | Hard | 2 | BACK-01, BACK-03 | blocked |
| BACK-05 | Support bounded overlap during opaque-token rotation | Medium | 3 | BACK-04 | blocked |
| BACK-06 | Persist principal revocation and enforce it on streams | Hard | 4 | BACK-05, BACK-08 | blocked |
| BACK-07 | Enforce configurable per-principal request and stream budgets | Hard | 3 | BACK-01, BACK-04, BACK-02 | blocked |
| BACK-08 | Persist command idempotency keys with atomic results | Hard | 3 | SDK-05, BACK-02 | blocked |
| BACK-09 | Introduce explicit snapshot migration with frozen version-one fixtures | Hard | 2 | SDK-05 | blocked |
| BACK-10 | Add named save slots with monotonic live revisions | Hard | 4 | BACK-08, BACK-09 | blocked |
| BACK-11 | Add a bounded single-owner runtime tick scheduler | Hard | 4 | AI-06, BACK-08 | blocked |
| BACK-12 | Separate storage readiness from process liveness | Easy | 2 | BACK-01, SDK-05 | blocked |
| BACK-13 | Add redacted request and command timing telemetry | Medium | 3 | BACK-02, SEC-02 | blocked |
| BACK-14 | Provide verified SQLite backup and offline restore utilities | Hard | 2 | SDK-05 | blocked |
| BACK-15 | Expose a bounded admin-only committed event history | Medium | 3 | BACK-02 | blocked |
| CLIENT-03 | Implement typed TypeScript HTTP world commands | Medium | 3 | CLIENT-02, BACK-02 | blocked |
| CLIENT-04 | Implement recoverable TypeScript WebSocket transport | Hard | 4 | CLIENT-03, BACK-03 | blocked |
| CLIENT-05 | Add an asynchronous Python stream iterator with recovery | Hard | 2 | CLIENT-01, BACK-03 | blocked |
| FE-02 | Connect public world projections to a scoped Zustand store | Medium | 5 | FE-01, CLIENT-04 | blocked |
| FE-03 | Add focus-safe configurable showcase input bindings | Easy | 2 | FE-01 | blocked |
| FE-04 | Add a bounded Rapier kinematic player controller | Hard | 3 | FE-03 | blocked |
| FE-05 | Implement an occlusion-aware third-person camera | Medium | 4 | FE-04 | blocked |
| FE-06 | Load manifest-backed GLB assets with bounded resource ownership | Hard | 2 | FE-01, GAME-02 | blocked |
| FE-07 | Drive NPC animation transitions from authoritative activity | Medium | 6 | FE-06, FE-02 | blocked |
| FE-08 | Add measured rendering quality presets | Medium | 3 | FE-06 | blocked |
| FE-09 | Add a skippable GSAP camera introduction | Medium | 5 | FE-05 | blocked |
| FE-10 | Build accessible backend-driven NPC dialogue UI | Hard | 6 | FE-02, SOC-07, CLIENT-03 | blocked |
| FE-11 | Show connection recovery and authorized save-slot status | Medium | 6 | FE-02, BACK-10 | blocked |
| GAME-04 | Execute persisted NPC waypoint progress in Python | Hard | 5 | GAME-03, AI-07 | blocked |
| GAME-05 | Add declarative validated world-object state transitions | Hard | 3 | GAME-01, SDK-05, BACK-09 | blocked |
| GAME-06 | Expose an actor-scoped evidence journal projection | Medium | 4 | GAME-05, MEM-02, BACK-02 | blocked |
| GAME-07 | Define one bounded investigation progression scenario | Hard | 5 | GAME-06, SOC-07, BACK-08 | blocked |
| DEV-02 | Create a separate authorized developer-inspector route | Hard | 6 | FE-02, BACK-04 | blocked |
| DEV-03 | Visualize NPC emotions and active goals in the inspector | Medium | 7 | DEV-02 | blocked |
| DEV-04 | Add a filtered private memory timeline to the inspector | Medium | 7 | DEV-02, MEM-02 | blocked |
| DEV-05 | Visualize directed relationships with an accessible table fallback | Medium | 7 | DEV-02, SOC-01 | blocked |
| DEV-06 | Add bounded event history and manual tick controls to the inspector | Medium | 7 | DEV-02, BACK-15, BACK-08 | blocked |
| DEV-07 | Preview validated scenario edits before creating a new world | Hard | 7 | DEV-02, SDK-06, CLIENT-03 | blocked |
| PERF-02 | Avoid full snapshot decoding during idle stream polling | Hard | 2 | BACK-03, SDK-05, PERF-01 | blocked |
| REL-03 | Add a non-root local backend container workflow | Medium | 3 | BACK-12, REL-01 | blocked |
| REL-04 | Prepare dry-run release artifacts and manual release gates | Medium | 3 | REL-01, BACK-14 | blocked |
