# CogniCore 2.0 — initial technical assessment

Assessed 2026-12-31 against commit `b74bb6a`, on Windows. The repository is a useful prototype, but is not a production-ready framework or an integrated SDK game demonstration. No application rewrite was performed.

## Setup completed

- Inspected the complete 42-file tracked tree, all Python modules, tests, frontend implementation/configuration, manifests, lockfile and documentation. No existing project or parent `AGENTS.md` was found in the inspected locations.
- Initial working tree was clean on `main`. Created `feat/cognicore-2-foundation-assessment`; no commits, resets, pushes or history changes.
- Created `.venv`, installed this SDK editable, pytest and audit tooling. Global Python was not changed. Pinned local pytest to `9.1.1`: the freshly resolved `9.2.0` failed internally on this machine before collecting tests (`NodeId._str_cache`).
- Repaired npm lock metadata, then successfully ran `npm ci`. Existing application dependency versions were retained; the diff adds/fixes optional `@emnapi` entries and normalizes peer markers. No `npm audit fix` or broad upgrade was applied.
- Added `*.egg-info/` to `.gitignore` for metadata produced by the editable Python installation.
- Installed 14 project-scoped skills with Codex's bundled `install-skill-from-github.py --dest <project>/.agents/skills`, pinned to upstream commit `9dd1234d3a3bbc23be6d0d46bce63c2962b940c6`. Preserved the upstream MIT license. These skills will be available for discovery on the next turn.
- Ran temporary development servers only on loopback and stopped them after verification. No provider credentials were used, no assets purchased, and no deployment performed.

## Repository and architecture

`cognicore/` is a synchronous Python SDK. `Character` composes emotion, relationship, memory, rumor and planning systems. `SimulationOrchestrator.step()` gathers observations, plans each character serially, resolves actions, reflects and decays emotions. `World` stores named locations, placements, clues and a bounded event log. The social graph is an export view of per-character relationships.

Memory documents persist in SQLite; TF-IDF ranking is recomputed in Python, with optional provider embeddings. Emotions, relationships, world state, RNG state and rumor trackers have no complete durable snapshot/restore mechanism. Goals, planning and world locations contain murder-mystery-specific rules. The SDK has useful module boundaries, but game-specific knowledge and provider implementation details remain coupled to its core.

The frontend is a 2,446-line `index.html` with CSS, DOM UI, game rules and an imperative Three.js scene in one file. Its five NPCs, five-day mystery, rumors, emotions and memories are independent JavaScript implementations. There is no Python API service or SDK connection in this checkout. React and Lucide are declared but not used by the game. The page loads **Three.js r128 from a CDN**, whereas npm declares `^0.184.0`; the built HTML still depends on that external script and Google Fonts.

Python package metadata declares version `0.1.1`, Python `>=3.10`, Requests and Pydantic. `cognicore.__version__` remains `0.1.0`. The separate `requirements.txt` also pulls FastAPI, Uvicorn and all provider SDKs despite the absent server. Python dependencies have open lower bounds and no committed resolution lock. npm has a lockfile, now repaired. The README still references the removed FastAPI/Silent Hollow demo and calls a nonexistent `RelationshipManager.get_trust()` method.

## Baseline results

| Check | Result and interpretation |
|---|---|
| Existing global Python environment | 6 tests passed; Requests dependency warning and a pyreadline destructor warning appeared |
| Isolated `.venv`, pytest 9.1.1 | **6 passed**, final recorded run 0.55 s; `pip check` passes |
| Original `npm ci`, npm 11.16.0 | **Failed**: missing/inconsistent optional `@emnapi` lock entries |
| `npm ci` after metadata repair | **Passed**, 137 packages installed |
| `npm run build` | **Passed**, Vite 8.0.16; `dist/index.html` 86.31 kB / gzip 21.18 kB; only 3 modules transformed |
| `npm run lint` | **Passed**, but configuration checks JS/JSX files, not the inline HTML game code |
| Browser smoke, 1280×720 | **Passed** startup, NPC selection, offline alibi dialogue, action decrement, next day/gossip, notebook search, physical clue, successful accusation and restart; no console errors/warnings returned on that path |
| npm audit | **13 affected packages**: 2 critical, 6 high, 5 moderate; production-only npm audit reports 0. CDN scripts are outside that audit |
| Python environment audit | Initially 67 advisory entries across pip, setuptools and filelock; upgrading local pip/setuptools leaves **44 entries in filelock 4.1.0**, a transitive audit-tool dependency, not an SDK runtime requirement |
| Targeted diagnostics | Reproduced five additional correctness problems below; these are separate from the original six tests |

The browser originally timed out against the sandboxed server; running the same server with approval outside the sandbox resolved it. Screenshots were inspected during startup, dialogue and the ending. This was a happy-path desktop smoke test, not a cross-browser, mobile, accessibility or frame-time certification. Live providers, full provider extras, load, concurrency and deployment were not tested.

Audit output is a dependency-database result, not proof that each advisory is reachable in the application. In particular, the npm findings are in development tooling; the existing CDN-loaded renderer and application-level vulnerabilities require separate review. Patched filelock versions requested by the audit require Python >=3.11; the resolver rejected them under 3.10. This is a development-tooling migration issue, not a new SDK dependency requirement.

Recorded output, package versions, dependency audits and reproducible diagnostics are in [assessment/](assessment/). Audit records retain package versions, advisory IDs, aliases and fixes; long descriptions are omitted to keep the repository small.

## Prioritized findings

| Priority | Finding and evidence | Required direction |
|---|---|---|
| P0 before public live mode | Browser API key is sent as `x-api-key` to the configured proxy; the suggested prefix is a third-party public proxy (`demo/frontend/index.html:1808`, `:1826`, `:1832`) | Server-side provider adapters and secrets; authenticated session endpoints, explicit origin policy, quotas and rate limits |
| P0 before untrusted dialogue | Player text is written into NPC memory then inserted with `innerHTML` (`index.html:1741`, `:2214`); provider responses also reach that memory sink | Render text as text/React children; explicit sanitized rich text only where required; CSP after extracting inline scripts |
| P1 | Planner accepts `json.loads()` results without a validated action schema (`planning/planner.py:91`); no bounded metadata/payload contract | Pydantic discriminated action models; validate actions and targets against server-owned state; treat prompts/memory/provider output as untrusted |
| P1 | `get_agent_state()` returns secrets, killer status and raw rumor facts; `SecretSystem` logs secret contents | Separate public/session/private debug DTOs; authorize diagnostics and redact logs; do not serialize internal state directly to players |
| P1, reproduced | `Character.act()` indexes the first goal before Planner's empty-goal fallback (`agents/agent.py:133`) | Explicit idle behavior for empty/completed goals and input validation |
| P1, reproduced | Consolidation clears only the in-memory cache; restart reloads the same short-term document (`memory/manager.py:205`) | Transactional consolidation status and deterministic recency/type queries |
| P1, reproduced | Secret disclosure updates a detached Memory object but does not save `exposed_to`; two conversations produce two copies (`simulation/orchestrator.py:255`) | Persist exposure and provenance; idempotent transfer keyed by original secret/recipient; distinguish own versus learned secrets |
| P1, reproduced | `SQLiteVectorStore(':memory:')` creates a schema on one connection and queries another, producing `no such table: memories` | Explicit connection lifetime/context ownership or reject/document unsupported storage modes |
| P1, reproduced | Generic first question to culprit calls `npc.emotions.update` before the alibi branch defines it (`index.html:1799`) | Define the method on the engine consistently; cover all dialogue branches |
| P1 | Provider exceptions become mock output (`llm/client.py:80`), without a caller-visible degraded status; provider calls are synchronous and action planning is serial | Async adapters with deadlines/cancellation, bounded concurrency, usage budgets, retries and explicit fallback status |
| P1 | Build/lint success does not validate the game script; no frontend tests, type checking, CI workflows, release gates or provider contract tests | TypeScript modules, Vitest, Playwright, Python contract/property tests, platform CI and package build checks |
| P1 release | README claims MIT but no root LICENSE is tracked; imported skill license does not license CogniCore | Owner must confirm/add CogniCore's license and align published metadata before commercial distribution |
| P2 | SQLite lacks an agent index, scans all agent memories, recomputes TF-IDF and sorts all results per query; secrets query top-100 relevance before filtering | Indexed typed storage/retrieval methods, retention, caching and measured scale thresholds; pgvector only when needed |
| P2 | SQLite context managers handle transactions but do not explicitly close connections; no WAL/migrations/pooling strategy | Explicit resource lifetime, schema migrations and concurrency tests |
| P2 | `result['embedding'][0]` in Gemini path appears to select a scalar from a flat embedding; vector dimensions/models are untracked | Provider-specific contract tests and dimension/model validation; migrate the legacy Gemini client |
| P2 | Module-global randomness, mutable snapshot references, unbounded stored memories/rumors, repeated full-state retrieval; reflection can decay emotions twice in a tick | Session-owned seeded RNG, immutable DTOs, bounded retention and single authoritative time advancement |
| P2 | Scene restart removes meshes without disposing geometry/materials (`index.html:1487`); each frame allocates colors/vectors and rewrites DOM labels | Asset ownership/disposal, shared geometry/materials, throttled UI updates, reusable temporaries |
| P2 | Two shadow-casting point lights plus a spot, no measured quality budgets; fixed-per-frame camera interpolation | Budget shadows, use delta-time motion, adaptive DPR and quality tiers, measure on Iris Xe |
| P2 | No locomotion, collisions, navmesh, skeletal assets or streaming; scene uses cylinders/spheres; desktop layout reserves 35% width for diagnostics and a 180px bottom panel | Playable controller/interaction loop, animated GLBs, collapsed debug UI, accessible DOM menus and responsive layouts |

Other release gaps: `.env` is not ignored, no documented secret handling policy, no package lock for Python, no save schema versioning, no tenant/session separation, and no stable provider/model configuration lifecycle. These are findings for the implementation phase; existing game behavior was preserved.

## Recommended architecture and compatible stack

Keep the SDK independently installable. Build an authenticated FastAPI service around it, with the Python domain runtime authoritative for character knowledge, emotions, relationships, secrets and consequential game actions. Separate scenario definitions from reusable mechanics. Use SQLite for local development with migrations and repository interfaces; introduce PostgreSQL/pgvector when measured concurrency or retrieval needs justify it. Do not add Redis or microservices by default.

Serve a TypeScript + React + Vite game client. Use HTTP commands and WebSocket events (SSE is sufficient if only server-to-client streaming is needed), with versioned schemas, session IDs, sequence numbers, idempotency keys and reconnect snapshots. Keep provider calls off the render/physics loop. Ship a deterministic rule-provider mode so the **same** Python SDK can demonstrate behavior without paid keys; a completely serverless browser mode would need a separately maintained engine and parity tests.

| Layer | Candidate baseline, verified against registry peer metadata | Responsibility |
|---|---|---|
| UI | React/React DOM 19.x; currently React 19.3.1 | Accessible DOM HUD, dialogue, notebook, settings; TypeScript strict mode |
| Renderer | Three.js 0.188.0 + `@react-three/fiber` 9.8.2 | WebGL2 first; scene composition and one render loop; WebGPU later as an independently tested path |
| Helpers | `@react-three/drei` 10.7.9 | GLB loading, animation helpers, controls, environment and performance monitor |
| Physics | `@react-three/rapier` 2.2.0 | Fixed-step player movement/collision, simple collider proxies; version owned by wrapper, not a separately forced Rapier version |
| Cinematics | GSAP 3.15.1 | Camera/UI timelines with explicit ownership; avoid fighting physics transforms |
| State | Zustand 5.1.1 | UI/session projections and selectors; high-frequency transforms stay in refs/physics state, not React updates |
| Optimization | Meshopt, KTX2, glTF Transform 4.5.1, optional `three-mesh-bvh` 0.10.1 | Offline asset conditioning, compressed delivery/GPU textures, profiled raycast acceleration |
| Diagnostics | Development-only `r3f-perf` 7.2.3, renderer counters, browser profiling/SpectorJS | Frame cost, draw calls, textures and memory; no production diagnostic panels by default |

**Compatibility constraint:** `postprocessing@6.39.6` declares Three.js `>=0.168.0 <0.188.0`. Do not force-install it with r188 or use `--legacy-peer-deps`. Recommended initial r188 path: minimal effects, with native Three.js passes only where measured and integrated through a single render owner. If `@react-three/postprocessing@3.2.4` is required immediately, select Three.js r187 and recheck all peers together. The imported skills target r188; verify changed APIs against the selected version, especially when using that r187 alternative. No proposed runtime packages were added in this phase, and peer-range verification is not an end-to-end integration test.

Suggested boundaries: `cognicore/` domain + ports, provider/storage adapters, `demo/backend/` API/session service, and `demo/frontend/src/` split into app, scene, player, characters, cinematics, UI, state and transport. Keep scenario content and an asset manifest independent of scene components. Use generated TS types from API schemas. Keep movement responsive locally while the server validates consequential actions.

Initial proposed budgets, to validate rather than claim achieved: 60 fps desktop / stable 30 fps low tier; approximately <=150 visible draw calls and <=500k visible triangles in the first scene; 1K textures for ordinary props and 2K only for hero assets; one principal shadow source; initial playable payload around 10–20 MB with deferred interiors/characters. Test on this Iris Xe machine, lower DPR before reducing gameplay functionality, and profile transitions/restarts. One world unit = one metre, consistent pivots, explicit collision proxies, animation clip naming and independent skeleton clones.

For the first playable vertical slice: a compact medieval inn/courtyard, walking and interacting, observing NPC schedules/gossip, gathering evidence, and a consequential conversation. A short introductory camera move should hand off promptly to player control. Keep goals and dialogue prominent; expose the intelligence inspector only on demand.

## Asset shortlist

| Source | Fit | Commercial/production considerations |
|---|---|---|
| [Quaternius Medieval Village](https://quaternius.com/packs/medievalvillage.html) | 44-model medieval environment starter | CC0; FBX/OBJ/Blend require GLB conversion |
| [Quaternius Medieval Village MegaKit](https://quaternius.com/packs/medievalvillagemegakit.html) | Best modular inn/village candidate; 304-model full collection and glTF export option | CC0; only a portion is free. Full asset and source/engine tiers are paid; prebuilt engine shaders/collisions are not a Three.js integration |
| [Universal Base Characters](https://quaternius.com/packs/universalbasecharacters.html) + [Universal Animation Library](https://quaternius.com/packs/universalanimationlibrary.html) | Humanoid bases and locomotion/emotes; glTF/GLB options | CC0; free subsets versus paid full/source versions. Inspect actual clip coverage, rigs, retargeting, clothing and root motion before selecting medieval NPCs |
| [Poly Haven Medieval Blocks 03](https://polyhaven.com/a/medieval_blocks_03) and [Medieval Cafe HDRI](https://polyhaven.com/a/medieval_cafe) | Stone PBR surfaces and lighting reference | [CC0 assets](https://polyhaven.com/license), commercial use permitted; resize maps/HDRIs and control realism to match stylized characters. An HDRI is not an explorable environment |
| [Kenney Castle Kit](https://kenney.nl/assets/castle-kit) | 75-file modular castle kit, useful for economical blockout/environment pieces | CC0; visual style needs harmonization with Quaternius |
| [Kenney Animated Characters Protagonists](https://kenney.nl/assets/animated-characters-protagonists) / [Retro](https://kenney.nl/assets/animated-characters-retro) | Animated character fallback/prototyping | CC0; less specifically medieval. Verify downloaded formats, skeletons and included clips before committing |

Prefer a consistent Quaternius-led stylized direction, selective Poly Haven materials/lighting, and Kenney where the silhouettes/palette fit. No assets were downloaded or purchased. Maintain an asset manifest with source URL, author, exact pack/version, license evidence, acquisition tier, conversion settings, scale, clips, collider and byte budgets. CC0 licensing and free access are distinct. Downloaded asset contents still need inspection; catalog claims do not establish actual rig compatibility.

GSAP uses its own [standard license](https://gsap.com/standard-license/), not MIT. Verify its terms for the intended framework distribution and retain notices; do not assume every recommended library has the same license. The npm peer/license metadata snapshot is in [stack-registry-metadata.json](assessment/stack-registry-metadata.json).

## Skills and tools

Used Game Studio's `game-studio`, `web-game-foundations`, `react-three-fiber-game`, `web-3d-asset-pipeline` and `game-playtest` guidance, plus Codex's skill installer and computer/browser tooling. Installed `threejs-` skills: **fundamentals, geometry, materials, lighting, textures, animation, loaders, shaders, postprocessing, interaction, performance, react-three-fiber, asset-pipeline, physics**. WebXR, audio, exporters and labels were excluded as unnecessary for this phase. Installation provenance is in [THREEJS_SKILLS.md](assessment/THREEJS_SKILLS.md).

Inventory found **100 SKILL.md files: 86 user/plugin-cache files plus 14 project skills**. Cache presence is not the same as enabled availability; cached duplicates/templates are recorded separately. [skills-inventory.json](assessment/skills-inventory.json) contains names, descriptions, paths and content hashes. [tool-inventory.json](assessment/tool-inventory.json) records exposed tool names; exposed connectors were not all authenticated or exercised.

| Available locally | Observed version/status |
|---|---|
| Python | 3.10.0 executable works; `py -0p` reports no registered runtimes |
| Node / npm | 24.18.0 / 11.16.0 |
| Git / uv | 2.49.0.windows.1 / 0.11.33 |
| Editor/browser | VS Code CLI; Chrome and Edge executables; in-app browser automation successfully exercised |
| Graphics | Intel Iris Xe, driver 31.0.101.4502; Windows reports 1 GiB AdapterRAM, which is not a reliable total shared-memory budget |
| Project checks | Vite, ESLint, pytest 9.1.1, pip-audit; local development server and offline game run |
| Not found in PATH | Blender, glTF Transform CLI, gltfpack, KTX/toktx/BasisU, FFmpeg, ImageMagick, Docker, GitHub CLI and global TypeScript CLI |

Available host capabilities include shell/files, web research, browser/native UI, persistent Node execution, image generation and connected design/media tools (Figma, Canva, Higgsfield, Sites and Sound), plus document/space tools. Game Studio is a skill bundle rather than a locally installed graphics engine. No Playwright test suite, Blender pipeline, GPU profiler capture or GLB validation pipeline exists in this repository yet.

## Next-phase gates

Implementation can begin on this branch. Before production release: resolve license ownership/file, remove browser provider secrets and unsafe HTML sinks, unify the demo with the Python runtime, repair persistence/action correctness, update vulnerable development dependencies and move to a maintained Python runtime (recommend Python 3.13 for new development), then establish CI, schema contracts, asset validation and measured performance/accessibility tests. Install Blender/KTX/glTF tooling when the selected asset pipeline requires it. No user credentials or paid asset decision blocks the first offline vertical slice.

Reference checks: [R3F React-major compatibility](https://r3f.docs.pmnd.rs/getting-started/introduction), [Rapier React integration](https://github.com/pmndrs/react-three-rapier), [Codex repository skill discovery](https://learn.chatgpt.com/docs/build-skills), [CloudAI-X skill source](https://github.com/CloudAI-X/threejs-skills), [legacy Gemini package notice](https://pypi.org/project/google-generativeai/).
