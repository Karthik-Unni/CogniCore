# Proposed pull request

Title: `feat: establish CogniCore 2.0 SDK and persistent backend foundation`

Base: `main`

Head: `feat/cognicore-2-foundation-assessment`

## Problem and outcome

CogniCore previously persisted memories independently of the rest of a simulation, embedded mystery-specific assumptions in its planner, and had no authoritative backend contract for a future game client. Restarting a process lost world and character state, while empty goals, repeated emotion decay and incomplete memory/secret bookkeeping caused correctness problems.

This change establishes a configurable offline Python engine with complete validated world persistence and an authenticated FastAPI interface. The integration example runs three NPCs and a player through real SDK events, interactions, memory retrieval, rumors and trust-based secret disclosure, and survives a complete server restart. The existing browser game is preserved as a legacy prototype; connecting the cinematic 3D client is Phase 3 work.

## Scope and commit organization

1. **Foundation:** Phase 1 repository/tool/security assessment and baseline evidence; 14 project-level Three.js skills with provenance and license; repaired frontend lockfile; ignore rules; owner-confirmed MIT license.
2. **SDK:** Generic scenario/action/event/goal contracts, validated serializable character/world state, corrected memory and secret lifecycle, world-owned RNG, provider validation/fallback improvements and associated regression tests. Python dependency metadata and a hashed Python 3.13 lock are included.
3. **Persistence:** Fixed-path SQLite world repository, atomic snapshot/update commits, optimistic revision checks, bounded replay history, capacity validation and concurrent-write/rollback tests.
4. **Backend API:** Typed HTTP commands, administrator and world/actor-bound player authorization, private/public projections, WebSocket authentication/replay/resync, API contract/security tests and the backend-driven example.
5. **Integration and CI:** Real subprocess restart/recovery test, schema exporter and Windows/Linux Python 3.13 verification workflow.
6. **Documentation:** Startup/API guide, migration notes, implementation log, Phase 2 verification/security assessment, packaged documentation and this review description.

Related tests accompany their implementation. Shared files were staged incrementally without rewriting the verified working-tree implementation. No credentials, environment files, virtual environments, local databases or generated caches are included. `.env.example` remains local and untracked under the requested exclusion rule; server setup is fully documented in `docs/BACKEND.md` without requiring that file.

## SDK behavior changes

- Empty or completed goal lists select IDLE; explicit configured actions replace hardcoded character/profession/location assumptions.
- The orchestrator advances emotional decay once per logical tick. Reflection consolidates memories only.
- Short-term restoration filters by type before choosing the latest entries. Consolidation creates a summary and archives its source rows atomically, so a restart does not resurrect them.
- Secret transfers persist both disclosure history and original identity. Repeated own-secret and third-party disclosure no longer creates duplicate recipient secrets.
- Action identity, target kind and proximity are validated before effects. Invalid autonomous output falls back safely.
- Snapshots preserve current and baseline emotions/relationships, personality, active/completed goals, memories, secrets, rumor knowledge, spatial/object/scenario state, tick and RNG state.
- The original `World()` location preset remains available through a compatibility adapter. Explicit world definitions are generic. Legacy memory-only databases cannot reconstruct missing historical state; migration limitations are documented.
- The Gemini adapter uses `google-genai`; provider failures expose degraded status and log generic errors. Paid providers were not live-tested or enabled in the backend.

## Backend and security boundaries

The Python SDK owns consequential actions and character intelligence. The renderer will consume projections through versioned JSON rather than duplicating those rules in JavaScript.

The server rejects invalid startup credentials, binds player credentials to one world and actor, rejects unknown request fields, bounds request sizes, and separates administrator debug information from public snapshots. Tokens are never sent in WebSocket URLs. Configured origins are explicit. No arbitrary provider proxy or browser credential-setting endpoint is added.

Each mutation reconstructs an isolated SDK runtime, applies validated changes and commits the complete snapshot plus public update in one SQLite transaction. Revision comparisons prevent lost updates. Failed operations leave the durable world unchanged. Unknown schema versions and inconsistent restoration references are rejected; snapshots contain JSON data rather than executable serialization.

The HTTP surface covers creating/loading worlds, characters, public/debug state, actions, interactions, events, ticks, memories, rumor knowledge, relationship graphs, explicit saves and resume. `/docs` and `/openapi.json` describe the HTTP contract; checked-in JSON schemas also cover snapshots and WebSocket frames.

## Verification

- Foundation staged tree: original **6 tests passed**.
- SDK staged tree: **37 tests passed**, with lint passing.
- Persistence staged tree: **40 tests passed**, with lint passing.
- Backend staged tree: **57 tests passed**, with lint passing.
- Integration staged tree: **58 tests passed**, including real abrupt process termination, fresh-interpreter recovery and WebSocket reconnect/replay.
- Ruff lint and format checks pass for all 41 SDK/test/example Python files.
- The verified Phase 2 baseline also records 40 core tests passing on the original Python 3.10 interpreter, 87% overall coverage and 96% API-module coverage.
- Existing frontend build and ESLint pass. The legacy inline game script still lacks meaningful frontend test coverage.
- Python wheel/source distribution and wheel imports pass; the MIT license, examples and documented contracts are packaged.
- Installed Python dependencies have no known advisories in the recorded Phase 2 audit. The unpublished local SDK cannot be checked against a package advisory database.
- Legacy frontend audit records 13 affected development-dependency entries (2 critical, 6 high, 5 moderate), with zero runtime-only entries.

One upstream Starlette/httpx test-client deprecation warning remains. Local backend verification ran on Windows; the added Linux/Windows GitHub workflow must be evaluated separately from local results. The small recorded benchmark (16 idle NPCs, 30 persisted ticks, approximately 54 ms median per tick) is not a production load or physics benchmark.

## Reproduce and review

1. Follow `docs/BACKEND.md` to install the hashed Python 3.13 environment and start the local service with a generated administrator token.
2. Run `python examples/backend_demo.py seed`, restart the service with the same storage directory, then run `python examples/backend_demo.py verify`.
3. Run `python -m pytest -q`, `ruff check cognicore tests examples`, and `ruff format --check cognicore tests examples`.
4. Inspect `docs/api/` against the real API; regenerate using `python examples/export_contracts.py` when the models change.
5. Review the behavior changes in `docs/MIGRATION_0_2.md` and release gates in `docs/PHASE2_REPORT.md`.

## Remaining release blockers

- Replace the legacy frontend's independent JavaScript simulation, unsafe HTML paths and browser/provider credential/proxy handling before public deployment; resolve its development dependency findings.
- Add production token lifecycle/account integration, rate limiting, request budgets, operational observability and backup/restore drills. Protect plaintext simulation storage with operating-system access controls and serve through TLS.
- Define long-lived memory retention/compaction and sustained workload limits. Whole-snapshot reconstruction and TF-IDF remain intentionally simple; snapshots are capped at 16 MB, with 100 stream updates retained before resync.
- Add navigation/collision validation, movement reconciliation, action cooldowns and scheduling for the playable client. Current movement validates named locations; interaction messages affect real memory/social state but do not generate NPC dialogue replies.
- Validate selected paid-provider SDKs/models, budgets and embedding migrations before enabling them. Verify Linux behavior in CI. No historical save slots, v1-to-future schema migration or durable command idempotency keys are provided yet.
- Verify exact acquired asset licenses/rigs and future renderer-library compatibility during Phase 3. No new assets were purchased or downloaded here.

This is ready for Phase 3 integration, not a declaration of public production-release readiness. This branch does not merge main, publish a package/release, deploy a service or begin the 3D implementation.
