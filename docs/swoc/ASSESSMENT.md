# Current repository assessment

Assessment baseline: `ded001c` on origin/main; contributor branch: `feat/swoc27-contributor-program`. Phase 1/2 merged through PRs [#1](https://github.com/Karthik-Unni/CogniCore/pull/1) and [#2](https://github.com/Karthik-Unni/CogniCore/pull/2). The subsequent main change adds the Agensi README link, which this update preserves. No SDK/runtime implementation is changed by the contributor-program setup.

The working repository, tracked path inventory, history, SDK modules, contracts, persistence, API, example, schemas, tests, packaging, lockfiles, CI, legacy frontend and historical reports were inspected. No repository AGENTS.md was found. Fourteen project Three.js skills are installed; Game Studio R3F guidance and performance/asset boundaries inform the planned client work.

## Maturity by area

| Area | Verified capability | Gap / evidence / planned work |
|---|---|---|
| Characters | Validated CharacterDefinition; reusable offline characters | Direct Character construction bypasses equivalent checks; SDK-01 |
| Emotions / relationships | Configurable baseline emotion decay; directed social metrics | Direct numeric APIs need finite/atomic validation; SDK-02/03; opt-in relationship decay absent |
| Goals / planning | Empty-goal IDLE; explicit actions; semantic execution validation | Missing-path diagnostics, protocol, eligibility alternatives and hysteresis absent; AI series |
| Memory | SQLite TF-IDF/vector retrieval, durable consolidation and restoration | Closed-store handling, relevance evaluation, filtering/provenance/retention and long summary coverage need work |
| Knowledge | Rumor propagation and trust-gated nonrepeated secret sharing | Fidelity-aware policy optionality, hop provenance and structured private explanations absent |
| Persistence | Complete v1 snapshots, RNG/tick, atomic updates, isolation and CAS conflict checks | No migration dispatcher or named slots; every mutation reconstructs a world; 16 MB cap and 100-update default history |
| HTTP | Typed FastAPI interfaces, action validation, principal world/actor scoping | Static tokens, heterogeneous errors, no idempotency, readiness probe, rate limits or telemetry |
| WebSocket | Auth-first frames, origin checks, replay/resync and durable sequences | Idle polls decode snapshots every 0.5 seconds; active-session expiry/revocation absent |
| Integration | API-driven three-NPC example and full restart tests | No client libraries; interactions do not return grounded NPC dialogue |
| Frontend | Legacy prototype builds and lints | Standalone inline intelligence, unsafe rendering/credential architecture and no real backend-driven 3D client; remains undeployed |
| Delivery | MIT license, hashed Python environment, Linux/Windows backend CI | Built-artifact core-only verification and release/backup operations incomplete |

Fresh baseline: **58 tests passed**, **87% overall statement coverage**, API 96%, persistence 95%, orchestrator 94%, planner 97%. SocialGraph has 0% coverage; LLM client 51%. One upstream Starlette/httpx deprecation warning remains. Tests include action/authorization validation, WebSocket recovery, isolation, concurrent writes and abrupt-process restart. Coverage percentages identify gaps; they do not certify correctness.

Frontend build/lint passed, but Vite transforms only three modules and ESLint targets JS/JSX rather than the inline prototype script. Those results are not a browser behavior or security validation. Fresh audit summaries and final contributor-tool checks are recorded in [verification](VERIFICATION.md).

At authenticated inventory time there were **no engineering issues, no milestones**, nine default labels and two closed PRs. Recent backend CI runs on main and the merged feature branch succeeded. GitHub private vulnerability reporting was disabled; the approved confidential fallback is in [SECURITY](../../SECURITY.md). Repository settings were inspected but not changed.

## Architectural decisions

Retain functioning SDK modules and SQLite persistence. Add contracts and policy seams before behavior changes. Keep three products—SDK, runtime and showcase—with Python authoritative and all clients consuming authorized DTOs. The proposed graphics set passed strict peer resolution in an isolated directory; this is dependency compatibility evidence, not rendered-game verification. See [architecture](../ARCHITECTURE.md).

The [80-candidate manifest](issues.json) distinguishes verified existing files from files planned by prerequisite issues. Twenty-six root tasks are initially ready; 54 remain blocked. Core write conflicts are documented separately. Existing fixes (empty goals, double decay, disclosure deduplication, snapshot persistence and restoration) are not reopened as filler tasks.

## Security and licensing posture

No public production deployment is approved. Provider credentials remain server-only; no arbitrary provider proxy is added. New templates direct vulnerabilities and sensitive misconduct away from public issues. Private reports are confidential without fixed response/resolution promises. MIT copyright and third-party notices are preserved. Asset licenses must be verified per item. Production authentication, operations, monitoring, dependency remediation and frontend replacement remain release gates.
