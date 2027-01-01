# Phase 2 technical assessment

## Outcome

The backend foundation is implemented on `feat/cognicore-2-foundation-assessment`, preserving the Phase 1 work. It runs the actual Python SDK offline and supports independent persistent worlds through validated HTTP commands and recoverable WebSocket updates. The three-NPC-plus-player example is verified across a complete, abrupt process restart. No frontend redesign, paid model calls, external deployment, publication or Git commit was performed.

Game Studio's `web-game-foundations` guidance informed simulation ownership, serializable state and the renderer/debug boundary. The installed Three.js skills remain available for Phase 3; no renderer-specific changes required them in this phase.

## Implemented

- Empty/completed goal handling, one emotion decay per tick, persistent secret disclosure/deduplication, transactional consolidation, correct typed/latest short-term restoration, semantic action validation and scenario-independent planning.
- Additional fixes: usable in-memory SQLite, explicit connection closure, indexed memory retrieval, secret retrieval beyond the old top-100 limit, copied configuration/state, persisted memory confidence, validated provider output, explicit degraded provider status, modern Gemini generation/embedding shape and safe dimension mismatch fallback.
- Configurable definitions for worlds, characters, objects, actions, events, emotional effects, relationships, weighted goals and completion conditions. Existing subsystem algorithms are retained; legacy location defaults are isolated in a compatibility adapter.
- Versioned JSON snapshots include all character intelligence, goals, spatial state, scenario state, time and world RNG. Validated restore rejects bad schema versions, missing/unknown references, invalid ranges and inconsistent placements. Complete world commits and stream records share an atomic SQLite transaction, with optimistic revision checks preventing lost updates.
- FastAPI authentication, administrator/player authorization, actor binding, request/body limits, typed responses, public/private projections, OpenAPI and exported JSON schemas. There is no provider proxy or credential-setting endpoint. Public updates omit secrets, private memories and hidden decision data.
- HTTP integration example with three NPCs plus player; real emotion changes, relationships, memory search, rumor propagation and trust-based secret sharing. MIT license added with the owner's explicit approval: Copyright (c) 2026 Karthik Unnikrishnan.

## Verification

| Check | Result |
|---|---|
| Original Python suite | 6/6 passed |
| Complete Python 3.13.9 suite | 58 passed; 1 upstream Starlette/httpx deprecation warning |
| Core compatibility on original Python 3.10.0 | 40 passed; backend not exercised on that interpreter |
| Coverage | 87% overall statement coverage; API 96%, persistence 95%, orchestrator 94%, planner 97% |
| Real server restart | Passed: two fresh interpreters, abrupt termination, durable state equality, continued ticks and WebSocket replay |
| API/security tests | Passed: malformed requests, invalid actions, reference validation, stale revisions, actor impersonation denial, debug/knowledge access, origin/auth rejection and request size limits |
| Isolation/atomicity | Passed: same character IDs across worlds, failed mutation rollback, concurrent revision conflicts, capacity rejection, consolidation rollback |
| Formatting/lint | Ruff check and format check pass for all 41 Python files in SDK/tests/examples |
| Packaging | Wheel and source distribution build successfully; LICENSE included |
| Existing frontend | Vite production build and ESLint pass; unchanged inline game script remains outside meaningful frontend test coverage |
| Python dependency audit | No known vulnerabilities among the 53 installed third-party packages; local unreleased SDK skipped by advisory lookup |
| Existing frontend audit | 13 affected dependency entries: 2 critical, 6 high, 5 moderate; development dependency tree. Runtime-only audit: 0 |
| CI | Added Windows/Linux Python 3.13 workflow with locked dependencies, tests, lint, audit and packaging; remote workflow has not run |

Reports are in `docs/assessment/phase2-tests.xml`, `phase2-coverage.json`, `phase2-python-audit.json`, `phase2-npm-audit.json`, `phase2-npm-runtime-audit.json` and `phase2-dependency-licenses.json`. Advisory results are a point-in-time check, not a guarantee. Optional paid-provider extras were not installed/audited or live-tested; install, audit and contract-test any selected provider before enabling it.

Local performance sample: 16 idle NPCs, 30 sequential single-tick operations with full persistence, 53.82 ms median / 72.21 ms maximum; final snapshot 199,688 bytes and 576 stored memories. This measures a small offline workload on this Windows machine, not a concurrency, high-frequency physics or production capacity benchmark. Streaming polls every 0.5 seconds. See `phase2-benchmark.json`.

The Python test client needed local socket permission outside the Windows sandbox because asyncio itself creates a local socket pair. Audits/build dependency downloads also required network permission. These checks subsequently completed. The previous interpreter/environment and uncommitted Phase 1 frontend lock changes were retained.

## Architecture and operating contract

Use the [backend guide](BACKEND.md) for startup, all endpoint routes, JSON request examples, authorization, storage and WebSocket recovery. `examples/backend_demo.py seed` creates the scenario; `verify` validates its saved state after restart. API schemas live in `docs/api/`; regenerate with `python examples/export_contracts.py`. [Migration notes](MIGRATION_0_2.md) document intentional SDK behavior changes and why old memory-only files cannot restore a complete historic world.

The persistence adapter loads an isolated SDK runtime, validates/applies a command, captures complete state, and commits snapshot plus public stream update with compare-and-swap revision protection. This emphasizes correctness and simple recovery at the current scale. It is synchronous, copies whole snapshots and recomputes TF-IDF; it is not a scalable actor scheduler. SQLite is appropriate for this local foundation. Measure sustained workloads before moving to normalized storage, background workers, PostgreSQL or incremental state events.

## Remaining release blockers and limits

1. **Legacy frontend security and integration:** it still contains browser provider credential handling, an arbitrary-provider proxy path, unsafe HTML sinks and its independent JavaScript simulation. The new service does not serve or invoke those paths. Replace them during Phase 3; do not publicly deploy the old demo. Its 13 development dependency findings also remain to be resolved before frontend release.
2. **Public-service operations:** static bearer provisioning has no account system, expiry, rotation API or per-user rate limits. Deploy behind TLS, bounded connections/body timeouts and rate limiting; protect storage with operating-system access controls. The SQLite file contains plaintext private simulation data. Add backup/restore drills, observability, quotas, request budgets and sustained load tests before public multi-user operation. Prefer one server worker initially; concurrent-write safety is tested, multi-worker operational scale is not.
3. **Long-lived worlds:** snapshots cap at 16 MB; mutations over capacity fail atomically. Memories are archived, not silently deleted, and currently grow. Define a retention/compaction policy before indefinite sessions. The stream retains 100 updates and otherwise resyncs. There are no named historical save slots, schema-upgrade migrations beyond initial v1, or durable command idempotency keys.
4. **Game mechanics:** location-level proximity is implemented; navigation, collision/path validation, authoritative movement reconciliation, action cooldowns and tick scheduling remain future integration work. Custom actions/events support declarative effects; arbitrary plugins/scripts are not loaded from requests. Player interactions store messages and execute social mechanics but do not yet produce generated dialogue responses.
5. **Providers and portability:** backend deliberately runs offline. Paid SDK adapters remain synchronous and need deployment-specific model selection, budgets, cancellation/retries and live contract tests. Equal embedding dimensions do not guarantee model compatibility. Only Windows backend execution was verified; CI for Linux is prepared, not yet run. The current Starlette test client emits one deprecation warning for httpx; it does not affect passing tests.
6. **Distribution:** repository MIT intent is now confirmed and the license is packaged. Dependency metadata inventory is recorded; retain applicable third-party notices when distributing. No new assets were acquired, so Phase 1's per-pack licensing/acquisition checks and GSAP distribution terms still apply to the future game. No ownership/license blocker remains for adding this repository's LICENSE.

## Phase 3 readiness

Ready to build the cinematic 3D client against the verified backend contract. Keep intelligence in Python and render projections in React Three Fiber/Three.js, with Drei, Rapier, GSAP and Zustand assigned their Phase 1 responsibilities. Recheck library peer compatibility when installing the actual renderer stack. Begin with a small scene using the existing API example world, real interactions and reconnect recovery; add cinematic presentation and assets around that working loop. This foundation is ready for integration, not yet a claim of public production-release readiness.
