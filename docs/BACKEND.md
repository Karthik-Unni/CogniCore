# CogniCore 2.0 backend foundation

The Python SDK is authoritative. This service runs offline, persists every successful mutation, and publishes renderer-independent JSON. It does not serve the legacy game, expose a provider proxy, or require provider API keys. Package version is 0.2.0; the product roadmap is CogniCore 2.0.

## Run locally

The working environment prepared for this phase is `.venv-phase2` with Python 3.13.9. From the repository root in PowerShell:

```powershell
$env:COGNICORE_ADMIN_TOKEN = & .\.venv-phase2\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
$env:COGNICORE_STORAGE_DIR = Join-Path $PWD '.data/local-worlds'
.\.venv-phase2\Scripts\python.exe -m uvicorn cognicore.backend.app:create_app --factory --host 127.0.0.1 --port 8000 --ws-max-size 4096 --limit-concurrency 64
```

Keep this token in the server/administration shell; never embed it in a game bundle. Startup refuses tokens shorter than 32 characters. Retain the storage directory across restarts. The API is at `http://127.0.0.1:8000`, interactive OpenAPI at `/docs`, machine-readable OpenAPI at `/openapi.json`. Use the **Authorize** button for HTTP examples. Health is unauthenticated at `/health`. The `.env.example` documents settings; the service does not implicitly load `.env`.

For a clean Python 3.13 environment (PowerShell; use `bin/python` on POSIX):

```powershell
python -m venv .venv-phase2
.\.venv-phase2\Scripts\python.exe -m pip install --require-hashes -r requirements-phase2.lock
.\.venv-phase2\Scripts\python.exe -m pip install --no-deps -e .
```

The lock includes backend and development tools, resolves across platforms for Python 3.13, and excludes optional paid-provider SDKs. Minimal SDK installation remains `pip install .`; backend dependencies are the `backend` extra. Test the lock on each target platform before deployment; only Windows was exercised locally.

## Example with three NPCs and a player

In a second shell, set the same `COGNICORE_ADMIN_TOKEN` and run:

```powershell
.\.venv-phase2\Scripts\python.exe examples/backend_demo.py seed
```

This creates Mira, Orin and Tess plus a player in `harbor`, stores a secret and rumor, submits a storm event, runs social encounters and a player message, advances two ticks, and saves. Assertions verify emotional change, relationship change, memory retrieval, rumor propagation, disclosure to a trusted friend, and withholding the secret from a less trusted NPC. Every value comes from the HTTP API and the SDK. Re-running `seed` against the same world returns a conflict; use `--world another-id` for another isolated world.

Stop the backend, restart it with the same storage directory, then run:

```powershell
.\.venv-phase2\Scripts\python.exe examples/backend_demo.py verify
```

The automated restart test uses two separate server processes, forcibly terminates the first after acknowledged commits, and verifies HTTP state plus WebSocket recovery in the second. Normal use should stop gracefully.

## Access model

HTTP uses `Authorization: Bearer TOKEN`. The administrator can create/configure worlds, seed knowledge, submit events and advance time. Player tokens are provisioned by the server operator and bound to exactly one world and character:

```json
{"a-separately-generated-long-random-player-token":{"world_id":"harbor","actor_id":"player"}}
```

Set that mapping as the server's `COGNICORE_PLAYER_TOKENS` environment variable. Generate tokens with `secrets.token_urlsafe(32)`; the example key is illustrative. Restart after changing the mapping. Players can read their world's public view, submit actions/interactions for their own actor, and retrieve only their own memories, rumor knowledge and outgoing relationship edges. Debug character state is administrator-only. There is no account registration, token issuance endpoint, expiry or refresh flow yet.

Public state contains IDs, display names/roles, locations, positions, current emotions, and public world objects. It excludes goals, personality, memories, secrets, rumor ground truth, internal decision summaries and relationship graphs. Object properties, names and role labels are **public author-authored content**: do not put hidden scenario facts in them. Memory retrieval returns content/type/time without internal secret metadata. Player memory access includes secrets that the player's character legitimately knows.

## HTTP contract

All paths below start with `/v1/worlds`. Responses are documented and validated by OpenAPI. Most mutations return `{"state": WorldView}` with a monotonically increasing `revision`. Optional `expected_revision` rejects stale mutations with HTTP 409; clients should include it and reload after conflicts. A failed validation does not commit a world or stream update. HTTP 401 means missing/invalid credentials, 403 insufficient access, 404 unknown world/character, 422 invalid command/state, 413 oversized body. There is no arbitrary snapshot-upload or file-path endpoint.

| Method and suffix | Access | Purpose |
|---|---|---|
| POST (root) | Admin | Create a definition plus zero or more characters; 201, existing ID 409 |
| GET (root) | Admin | List world IDs |
| GET `/{id}` | World member | Public world snapshot |
| POST `/{id}/load`, `/{id}/resume` | Admin | Load latest durable state; no rewind or mutation |
| POST `/{id}/save` | Admin | Explicit checkpoint; all other mutations already autosave |
| POST `/{id}/characters` | Admin | Create a character with personality, goals, baselines and position |
| GET `/{id}/characters/{actor}` | World member | Public character state |
| GET `/{id}/characters/{actor}/debug` | Admin | Private configuration, goals, emotions, relationships, rumor ground truth, latest decision |
| POST `/{id}/actions` | Admin / bound actor | Validate and execute configured action |
| POST `/{id}/interactions` | Admin / bound actor | Store the supplied message in target memory and execute SDK social encounter |
| POST `/{id}/events` | Admin | Apply a configured event to validated recipients |
| POST `/{id}/ticks` | Admin | Advance 1–100 logical ticks as one atomic command |
| PATCH `/{id}/state` | Admin | Replace scenario flags and update character positions |
| POST `/{id}/characters/{actor}/memories` | Admin | Add typed memory or own secret |
| GET `/{id}/characters/{actor}/memories` | Admin / own actor | Retrieve latest memories or TF-IDF search with `query`; `limit` 1–100 |
| POST `/{id}/characters/{actor}/rumors` | Admin | Seed validated rumor knowledge |
| GET `/{id}/characters/{actor}/knowledge` | Admin / own actor | Known rumor content/fidelity, without ground-truth facts |
| GET `/{id}/relationships` | Admin / own edges | Directed relationship graph |

Example requests using an existing authenticated `httpx.Client`:

```python
client.post('/v1/worlds', json={
    'definition': {'id': 'station', 'locations': ['atrium', 'lab'],
        'events': {'alarm': {'emotions': {'fear': 0.3}}}},
    'characters': [{'id': 'guide', 'name': 'Guide'}, {'id': 'player', 'name': 'Visitor'}]
}).raise_for_status()
client.post('/v1/worlds/station/events', json={
    'expected_revision': 1,
    'event': {'type': 'alarm', 'description': 'The station alarm sounded.', 'targets': ['guide']}
}).raise_for_status()
client.post('/v1/worlds/station/interactions', json={
    'expected_revision': 2, 'actor_id': 'player', 'target_id': 'guide', 'message': 'Can I help?'
}).raise_for_status()
client.post('/v1/worlds/station/ticks', json={'count': 1, 'expected_revision': 3}).raise_for_status()
```

Interactions currently change real social state and memory; they do not invent an NPC dialogue response. `TALK` transfers rumors/secrets **from actor to target** according to SDK rules. NPC-to-player disclosure therefore occurs when the NPC chooses a configured TALK goal or the administrator submits that NPC action. The future game can display the player's newly acquired knowledge. Arbitrary player messages are stored as data, not executed as instructions.

## WebSocket protocol v1

Connect to `/v1/worlds/{id}/stream`. Within five seconds send:

```json
{"type":"auth","token":"PLAYER_TOKEN","after":12}
```

Omit `after` for an initial public `snapshot`. With a valid cursor, the server replays `update` frames after that sequence, then sends `ready`. Each update contains `world_id`, `sequence`, `type`, `protocol_version:1` and a complete public `state`. Subsequent committed mutations appear live; a tick batch emits one update. A cursor older than the retained 100 updates, or ahead of the world, receives `resync` with the current full state. Invalid credentials, origin, messages or world binding close with code 1008. Send the literal text `ping` to receive `pong`; do not send mutation commands on the socket.

Reconnect with the last applied sequence. Replace projected state only when sequence increases; handle snapshot/resync as replacement. A sequence gap must trigger resync/reconnect. Do not blindly retry a mutation after a network timeout: use the expected revision and read state first. There are no durable idempotency keys in this version.

Browser origins default to `http://localhost:5173` and `http://127.0.0.1:5173`; override with comma-separated `COGNICORE_ALLOWED_ORIGINS`. Wildcards are rejected. Non-browser clients may omit Origin but still require authentication. Tokens are in the first frame, never the URL. The documented Uvicorn command bounds incoming WebSocket frames to 4096 bytes. Streaming polls committed storage every 0.5 seconds; it is not a physics transport.

## Engine and persistence boundaries

`contracts.py` defines scenarios and commands; `state.py` owns schema-version-1 snapshots; `persistence.py` owns transactional storage; `backend/` handles authentication, validation, projections and transport. Existing emotion, relationship, secret, rumor and TF-IDF subsystems remain in the SDK. The API reconstructs an isolated SDK runtime for each operation, applies the command, validates the result, then atomically commits both the snapshot and public update. Failed operations discard the temporary runtime. SQLite compare-and-swap revisions prevent lost updates across processes.

Snapshots include personality, emotional current/baseline/decay state, relationship current/baseline state, active/completed goals, memories and secret disclosure metadata, rumor knowledge, placements/positions, objects, flags, legacy clues, logical tick and world-owned random state. They contain JSON data, never pickle, executable callbacks, provider clients or credentials. Unknown schema versions and inconsistent references are rejected. The SQLite database uses WAL, full synchronization, database schema version 1 and explicit connection closure. Snapshot/update changes are one transaction. World IDs are validated keys; all worlds live in the server-selected fixed `worlds.sqlite3` path. Back up using SQLite's backup API or after clean shutdown, rather than copying only the main file while WAL is active.

Initial bounds: 256 characters, 256 locations, 1,000 objects, 64 action types, 128 event types, 256 KiB request bodies, 16 MB serialized snapshot, 100 retained stream updates. Exceeding snapshot capacity rejects the mutation; it does not silently discard memories. Archived short-term memories remain searchable, and memory retention/compaction needs an explicit product policy before long-running production worlds.

Actions declare target kind, proximity, emotional effects and relationship effects. Built-ins IDLE/MOVE/TALK/SEARCH/ACCUSE/INTERACT have engine-owned semantics. Custom named actions can apply declared effects without executing code. Events declare emotional and relationship deltas; event sources/targets are checked before changes. Goal priority weights and completion use safe dotted paths such as `world.flags.safe` or `agent.emotions.fear`, with an explicit action. This is intentionally a small declarative evaluator, not a script interpreter or a full planning language.

## Phase 3 client integration

Three.js/R3F, Unity, Godot and Unreal consume the same JSON contract. Use stable character/object IDs, metres, Y-up positions and logical ticks. The renderer owns visual animation, local interpolation, camera and VFX; Python owns knowledge and consequential actions. Zustand should hold projections/connection state, never duplicate secret, emotion or rumor rules. Player physics/navigation and authoritative collision validation remain Phase 3 work; MOVE currently validates named locations and resets the position within that location, while administrative position updates support scene synchronization.

Generate client types from OpenAPI; the WebSocket frame schema is also exported in `docs/api/stream-frame.schema.json`. Render all narrative strings as escaped text (React text children or DOM `textContent`), never raw HTML. Treat the admin inspector as a separate authenticated surface. Keep Rapier's high-frequency local transforms off this logical-tick update stream.

See [migration notes](MIGRATION_0_2.md), [verification and release blockers](PHASE2_REPORT.md), and the [implementation log](IMPLEMENTATION_LOG.md).
