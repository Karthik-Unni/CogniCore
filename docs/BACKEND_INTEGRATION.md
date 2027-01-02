# Backend integration

The canonical endpoint and WebSocket reference is [BACKEND.md](BACKEND.md), backed by [OpenAPI](api/openapi.json) and the [stream schema](api/stream-frame.schema.json). These interfaces are implemented; typed Python/TypeScript client packages remain contributor work.

1. Install the backend extra or the Python 3.13 contributor lock.
2. Generate an administrator token and set `COGNICORE_ADMIN_TOKEN` in the trusted server environment. The backend does not load `.env` implicitly.
3. Start Uvicorn on loopback using the platform setup guide. Keep `.data` persistent between restarts.
4. Use `Authorization: Bearer TOKEN` for HTTP. Provision a separate world/actor-bound player token for an untrusted client; never ship the administrator token to a browser.
5. Create a world via POST `/v1/worlds`, submit `/events`, `/actions` or `/interactions`, and advance `/ticks`. Most mutations return a public world state and increasing revision. Include `expected_revision`; on 409 reload before retrying. Do not blindly retry a timed-out mutation: command idempotency is not implemented yet.
6. Connect to `/v1/worlds/{id}/stream`; send `{"type":"auth","token":"PLAYER_TOKEN","after":12}` as the first frame, omitting `after` initially. Replace projections on snapshot/resync; apply only increasing sequences and reconnect on gaps. Never put tokens in the URL.

A public world snapshot is not a private intelligence dump. Debug endpoints require admin access, and memory/rumor/relationship access is bound to the authorized actor. Treat all narrative strings as text, including names, rumors and memories. Browser clients should use React text children or `textContent`, never raw HTML.

The runtime owns knowledge and consequential actions. Three.js, Unity, Godot and Unreal can consume the same JSON; visual interpolation and local input do not authorize a client to mutate NPC intelligence. Current position coordinates use metres/Y-up conventions in the integration plan; movement collision and reconciliation are not implemented yet.

For a local end-to-end demonstration, run `python examples/backend_demo.py seed` in a second terminal with the same admin token, restart the backend, then run `python examples/backend_demo.py verify`. This is an offline example with real SDK state and no model calls. Production authentication lifecycle, budgets, scheduling and observability are roadmap items.
