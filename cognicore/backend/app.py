"""Server-owned intelligence; no provider proxy or browser provider credentials."""

import asyncio
import json
import os
import secrets
from contextlib import contextmanager
from dataclasses import dataclass

from fastapi import Depends, FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool

from cognicore.backend.schemas import (
    ActionRequest,
    CreateWorld,
    EventRequest,
    InteractionRequest,
    KnowledgeView,
    MemoryRequest,
    MemoryView,
    MutationResponse,
    RelationshipEdge,
    Revision,
    RumorRequest,
    SocketAuth,
    StatePatch,
    TickRequest,
)
from cognicore.contracts import Action, CharacterView, Identifier, StreamFrame, WorldView
from cognicore.memory.memory_types import MemoryType
from cognicore.persistence import Conflict, WorldRepository
from cognicore.rag.vector_store import SQLiteVectorStore
from cognicore.simulation.orchestrator import SimulationOrchestrator
from cognicore.state import CharacterDefinition, CharacterState, restore
from cognicore.world.environment import World


class BodyLimit:
    """Bound actual body bytes, including requests without Content-Length."""

    def __init__(self, app, limit=262144):
        self.app, self.limit = app, limit

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        chunks, total = [], 0
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            total += len(message.get("body", b""))
            if total > self.limit:
                return await JSONResponse({"detail": "request body too large"}, 413)(
                    scope, receive, send
                )
            chunks.append(message)
            if not message.get("more_body", False):
                break

        async def buffered():
            return chunks.pop(0) if chunks else await receive()

        await self.app(scope, buffered, send)


@dataclass(frozen=True)
class Principal:
    admin: bool
    world_id: str | None = None
    actor_id: str | None = None


def create_app(storage_dir=None, admin_token=None, player_tokens=None, allowed_origins=None):
    admin_token = admin_token or os.environ.get("COGNICORE_ADMIN_TOKEN", "")
    if len(admin_token) < 32:
        raise ValueError("COGNICORE_ADMIN_TOKEN must contain at least 32 characters")
    player_tokens = (
        player_tokens
        if player_tokens is not None
        else json.loads(os.environ.get("COGNICORE_PLAYER_TOKENS", "{}"))
    )
    for token, binding in player_tokens.items():
        if len(token) < 32 or token == admin_token or set(binding) != {"world_id", "actor_id"}:
            raise ValueError("invalid player token configuration")
        WorldRepository.validate_id(binding["world_id"])
        WorldRepository.validate_id(binding["actor_id"])
    origins = (
        allowed_origins
        if allowed_origins is not None
        else os.environ.get(
            "COGNICORE_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
    )
    if "*" in origins:
        raise ValueError("explicit origins are required")
    repository = WorldRepository(storage_dir or os.environ.get("COGNICORE_STORAGE_DIR", ".data"))
    app = FastAPI(
        title="CogniCore",
        version="0.2.0",
        description="Authoritative character simulation API. All mutations persist atomically. See docs/BACKEND.md for authentication and WebSocket protocol.",
    )
    app.state.repository = repository
    app.add_middleware(BodyLimit)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_methods=["GET", "POST", "PATCH"],
        allow_headers=["Authorization", "Content-Type"],
    )

    def authenticate(token):
        if secrets.compare_digest(token.encode(), admin_token.encode()):
            return Principal(True)
        for key, binding in player_tokens.items():
            if secrets.compare_digest(token.encode(), key.encode()):
                return Principal(False, **binding)
        raise HTTPException(401, "invalid credentials", headers={"WWW-Authenticate": "Bearer"})

    bearer = HTTPBearer(auto_error=False)

    def principal(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
        if credentials is None:
            raise HTTPException(
                401, "Bearer authentication required", headers={"WWW-Authenticate": "Bearer"}
            )
        return authenticate(credentials.credentials)

    def authorize(p, world_id, admin=False, actor_id=None):
        if not p.admin and (
            admin or p.world_id != world_id or (actor_id and p.actor_id != actor_id)
        ):
            raise HTTPException(403, "access denied")

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request, exc):
        return JSONResponse(
            {
                "detail": [
                    {"loc": e["loc"], "msg": e["msg"], "type": e["type"]} for e in exc.errors()
                ]
            },
            422,
        )

    @app.exception_handler(Conflict)
    async def conflict(request, exc):
        return JSONResponse({"detail": str(exc)}, 409)

    @app.exception_handler(ValueError)
    async def invalid_command(request, exc):
        # Never echo input values, snapshots, tokens, or provider exception details.
        return JSONResponse({"detail": "invalid command or state"}, 422)

    @app.exception_handler(KeyError)
    async def missing(request, exc):
        return JSONResponse({"detail": "world or character not found"}, 404)

    @contextmanager
    def loaded(world_id):
        sim, store = restore(repository.load(world_id))
        try:
            yield sim, store
        finally:
            store.close()

    def mutate(world_id, request, kind, operation):
        _, update = repository.mutate(world_id, operation, kind, request.expected_revision)
        return MutationResponse(state=update.state)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "engine": "offline", "version": "0.2.0"}

    @app.get("/v1/worlds", response_model=list[str])
    def worlds(p=Depends(principal)):
        authorize(p, "", admin=True)
        return repository.list_worlds()

    @app.post("/v1/worlds", response_model=MutationResponse, status_code=201)
    def create(body: CreateWorld, p=Depends(principal)):
        authorize(p, body.definition.id, admin=True)
        sim = SimulationOrchestrator(World(body.definition))
        with SQLiteVectorStore(":memory:") as store:
            for spec in body.characters:
                sim.register_character(spec.build(store), spec.location, spec.position)
            update = repository.commit(sim, store, 0, "created")
        return MutationResponse(state=update.state)

    @app.get("/v1/worlds/{world_id}", response_model=WorldView)
    def world(world_id: Identifier, p=Depends(principal)):
        authorize(p, world_id)
        with loaded(world_id) as (sim, store):
            return sim.public_view()

    @app.post("/v1/worlds/{world_id}/load", response_model=WorldView)
    @app.post("/v1/worlds/{world_id}/resume", response_model=WorldView)
    def resume(world_id: Identifier, p=Depends(principal)):
        authorize(p, world_id, admin=True)
        return world(world_id, p)

    @app.post("/v1/worlds/{world_id}/save", response_model=MutationResponse)
    def save(world_id: Identifier, body: Revision, p=Depends(principal)):
        authorize(p, world_id, admin=True)
        return mutate(world_id, body, "saved", lambda sim, store: None)

    @app.post("/v1/worlds/{world_id}/characters", response_model=MutationResponse, status_code=201)
    def add_character(world_id: Identifier, body: CharacterDefinition, p=Depends(principal)):
        authorize(p, world_id, admin=True)
        return mutate(
            world_id,
            Revision(),
            "character_created",
            lambda sim, store: sim.register_character(
                body.build(store), body.location, body.position
            ),
        )

    @app.get("/v1/worlds/{world_id}/characters/{character_id}", response_model=CharacterView)
    def character(world_id: Identifier, character_id: Identifier, p=Depends(principal)):
        view = world(world_id, p)
        for item in view.characters:
            if item.id == character_id:
                return item
        raise KeyError(character_id)

    @app.get("/v1/worlds/{world_id}/characters/{character_id}/debug", response_model=CharacterState)
    def debug(world_id: Identifier, character_id: Identifier, p=Depends(principal)):
        authorize(p, world_id, admin=True)
        for item in repository.load(world_id).characters:
            if item.definition.id == character_id:
                return item
        raise KeyError(character_id)

    @app.post("/v1/worlds/{world_id}/actions", response_model=MutationResponse)
    def action(world_id: Identifier, body: ActionRequest, p=Depends(principal)):
        authorize(p, world_id, actor_id=body.actor_id)
        return mutate(
            world_id,
            body,
            "action",
            lambda sim, store: sim.submit_action(body.actor_id, body.action),
        )

    @app.post("/v1/worlds/{world_id}/interactions", response_model=MutationResponse)
    def interact(world_id: Identifier, body: InteractionRequest, p=Depends(principal)):
        authorize(p, world_id, actor_id=body.actor_id)

        def operation(sim, store):
            command = Action(type="TALK", target=body.target_id)
            sim.validate_action(body.actor_id, command)
            sim.agents[body.target_id].memory.add_memory(
                body.message,
                MemoryType.SOCIAL,
                timestamp=sim.tick,
                related_entities=[body.actor_id],
            )
            sim.submit_action(body.actor_id, command)

        return mutate(world_id, body, "interaction", operation)

    @app.post("/v1/worlds/{world_id}/events", response_model=MutationResponse)
    def event(world_id: Identifier, body: EventRequest, p=Depends(principal)):
        authorize(p, world_id, admin=True)
        return mutate(world_id, body, "event", lambda sim, store: sim.submit_event(body.event))

    @app.post("/v1/worlds/{world_id}/ticks", response_model=MutationResponse)
    def ticks(world_id: Identifier, body: TickRequest, p=Depends(principal)):
        authorize(p, world_id, admin=True)

        def operation(sim, store):
            for _ in range(body.count):
                sim.step()

        return mutate(world_id, body, "ticks", operation)

    @app.patch("/v1/worlds/{world_id}/state", response_model=MutationResponse)
    def patch(world_id: Identifier, body: StatePatch, p=Depends(principal)):
        authorize(p, world_id, admin=True)

        def operation(sim, store):
            if not set(body.positions).issubset(sim.agents):
                raise ValueError("unknown character")
            if body.flags is not None:
                sim.world.flags = body.flags
            sim.world.positions.update(body.positions)

        return mutate(world_id, body, "state", operation)

    @app.post(
        "/v1/worlds/{world_id}/characters/{character_id}/memories", response_model=MutationResponse
    )
    def remember(
        world_id: Identifier, character_id: Identifier, body: MemoryRequest, p=Depends(principal)
    ):
        authorize(p, world_id, admin=True)

        def operation(sim, store):
            manager = sim.agents[character_id].memory
            if body.memory_type == MemoryType.SECRET:
                manager.add_secret(
                    body.content, body.secrecy_level, body.expose_penalty, sim.tick, []
                )
            else:
                manager.add_memory(
                    body.content, body.memory_type, body.importance, timestamp=sim.tick
                )

        return mutate(world_id, body, "memory", operation)

    @app.get(
        "/v1/worlds/{world_id}/characters/{character_id}/memories", response_model=list[MemoryView]
    )
    def memories(
        world_id: Identifier,
        character_id: Identifier,
        query: str | None = Query(None, max_length=1000),
        limit: int = Query(50, ge=1, le=100),
        p=Depends(principal),
    ):
        authorize(p, world_id, actor_id=character_id)
        with loaded(world_id) as (sim, store):
            manager = sim.agents[character_id].memory
            records = (
                manager.query_memories(query, limit)
                if query
                else [
                    manager.from_record(row)
                    for row in store.list_memories(character_id, limit=limit)
                ]
            )
            return [
                MemoryView(
                    id=m.id,
                    content=m.content,
                    memory_type=m.memory_type,
                    importance=m.importance,
                    timestamp=m.timestamp,
                )
                for m in records
            ]

    @app.post(
        "/v1/worlds/{world_id}/characters/{character_id}/rumors", response_model=MutationResponse
    )
    def rumor(
        world_id: Identifier, character_id: Identifier, body: RumorRequest, p=Depends(principal)
    ):
        authorize(p, world_id, admin=True)

        def operation(sim, store):
            if (
                body.rumor.origin_agent_id not in sim.agents
                or body.rumor.about_agent_id not in sim.agents
            ):
                raise ValueError("unknown rumor reference")
            sim.agents[character_id].rumors.known_rumors[body.rumor.id] = body.rumor.model_copy(
                deep=True
            )

        return mutate(world_id, body, "rumor", operation)

    @app.get(
        "/v1/worlds/{world_id}/characters/{character_id}/knowledge", response_model=KnowledgeView
    )
    def knowledge(world_id: Identifier, character_id: Identifier, p=Depends(principal)):
        authorize(p, world_id, actor_id=character_id)
        with loaded(world_id) as (sim, store):
            return KnowledgeView(
                character_id=character_id,
                rumors=[
                    r.model_dump(include={"id", "content", "fidelity", "spread_count"})
                    for r in sim.agents[character_id].rumors.get_rumors_to_share()
                ],
            )

    @app.get("/v1/worlds/{world_id}/relationships", response_model=list[RelationshipEdge])
    def relationships(world_id: Identifier, p=Depends(principal)):
        authorize(p, world_id)
        with loaded(world_id) as (sim, store):
            return [
                RelationshipEdge(source=a.id, target=target, metrics=metrics)
                for a in sim.agents.values()
                if p.admin or a.id == p.actor_id
                for target, metrics in a.relationships.get_all_relationships().items()
            ]

    @app.websocket("/v1/worlds/{world_id}/stream")
    async def stream(websocket: WebSocket, world_id: str):
        origin = websocket.headers.get("origin")
        if origin and origin not in origins:
            return await websocket.close(code=1008)
        await websocket.accept()
        try:
            raw = await asyncio.wait_for(websocket.receive_text(), timeout=5)
            if len(raw) > 4096:
                return await websocket.close(code=1008)
            auth = SocketAuth.model_validate_json(raw)
            p = authenticate(auth.token)
            authorize(p, world_id)
            WorldRepository.validate_id(world_id)
            cursor = auth.after
            initial = True
            while True:
                snapshot, updates, valid = await run_in_threadpool(
                    repository.replay, world_id, cursor if cursor is not None else -1
                )
                if cursor is None or not valid:
                    sim, store = await run_in_threadpool(restore, snapshot)
                    try:
                        frame = StreamFrame(
                            type="snapshot" if cursor is None else "resync",
                            sequence=snapshot.revision,
                            state=sim.public_view(),
                        )
                    finally:
                        store.close()
                    await websocket.send_json(frame.model_dump(mode="json"))
                else:
                    for update in updates:
                        await websocket.send_json(
                            StreamFrame(
                                type="update", sequence=update.sequence, update=update
                            ).model_dump(mode="json")
                        )
                cursor = snapshot.revision
                if initial:
                    await websocket.send_json(
                        StreamFrame(type="ready", sequence=cursor).model_dump(mode="json")
                    )
                    initial = False
                # Poll committed data so reconnects and other worker commits are visible.
                try:
                    message = await asyncio.wait_for(websocket.receive_text(), timeout=0.5)
                    if message != "ping":
                        return await websocket.close(code=1008)
                    await websocket.send_json(
                        StreamFrame(type="pong", sequence=cursor).model_dump(mode="json")
                    )
                except asyncio.TimeoutError:
                    pass
        except (WebSocketDisconnect, RuntimeError):
            pass
        except (HTTPException, ValueError, KeyError, ValidationError, asyncio.TimeoutError):
            await websocket.close(code=1008)

    return app
