import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from cognicore.backend.app import create_app
from examples.backend_demo import scenario, seed, verify

ADMIN = "test-admin-" + "a" * 32
PLAYER = "test-player-" + "b" * 32
AUTH = {"Authorization": "Bearer " + ADMIN}
PLAYER_AUTH = {"Authorization": "Bearer " + PLAYER}


@pytest.fixture
def client(tmp_path):
    app = create_app(tmp_path, ADMIN, {PLAYER: {"world_id": "harbor", "actor_id": "player"}})
    with TestClient(app, headers=AUTH) as client:
        yield client


def create(client, world_id="harbor"):
    response = client.post("/v1/worlds", json=scenario(world_id))
    assert response.status_code == 201, response.text
    return response.json()["state"]


def test_demo_and_app_reconstruction(client, tmp_path):
    seed(client)
    old = client.get("/v1/worlds/harbor").json()
    with TestClient(create_app(tmp_path, ADMIN), headers=AUTH) as resumed:
        assert verify(resumed)["verified"]
        assert resumed.post("/v1/worlds/harbor/resume").json() == old


def test_create_and_state_endpoints(client):
    state = create(client)
    assert state["revision"] == 1
    assert client.get("/v1/worlds").json() == ["harbor"]
    assert client.post("/v1/worlds/harbor/load").json() == state
    response = client.post("/v1/worlds/harbor/characters", json={"id": "new", "name": "New"})
    assert response.status_code == 201
    assert client.get("/v1/worlds/harbor/characters/new").json()["name"] == "New"
    assert (
        client.patch(
            "/v1/worlds/harbor/state",
            json={"flags": {"safe": True}, "positions": {"new": {"x": 12}}},
        ).status_code
        == 200
    )
    assert client.get("/v1/worlds/harbor/characters/new").json()["position"]["x"] == 12
    assert (
        client.post("/v1/worlds/harbor/characters", json={"id": "new", "name": "Dup"}).status_code
        == 422
    )
    assert client.post("/v1/worlds", json=scenario()).status_code == 409


@pytest.mark.parametrize(
    "payload",
    [
        {"actor_id": "mira", "action": {"type": "MOVE", "target": "absent"}},
        {"actor_id": "unknown", "action": {"type": "IDLE"}},
        {"actor_id": "mira", "action": {"type": "MOVE", "target": "dock", "extra": True}},
        {"actor_id": "mira", "action": {"type": "NO_SUCH_ACTION"}},
    ],
)
def test_action_validation_atomic(client, payload):
    before = create(client)
    assert client.post("/v1/worlds/harbor/actions", json=payload).status_code == 422
    assert client.get("/v1/worlds/harbor").json() == before


def test_schema_validation_and_body_limit(client):
    create(client)
    for body in [{"count": 0}, {"count": 101}, {"count": 1, "api_key": "do-not-echo"}]:
        response = client.post("/v1/worlds/harbor/ticks", json=body)
        assert response.status_code == 422
        assert "do-not-echo" not in response.text
    assert (
        client.post(
            "/v1/worlds/harbor/events",
            json={"event": {"type": "storm", "description": "hi", "targets": ["mira", "unknown"]}},
        ).status_code
        == 422
    )
    assert client.get("/v1/worlds/harbor").json()["revision"] == 1
    assert client.post("/v1/worlds", content=b"x" * 262145).status_code == 413
    assert client.post("/v1/worlds", json={"definition": {"id": "../escape"}}).status_code == 422
    assert (
        client.patch(
            "/v1/worlds/harbor/state",
            content='{"positions":{"mira":{"x":NaN}}}',
            headers={"Content-Type": "application/json"},
        ).status_code
        == 422
    )


def test_auth_visibility_and_actor_binding(client):
    seed(client)
    assert client.get("/v1/worlds/harbor", headers={"Authorization": ""}).status_code == 401
    assert client.get("/v1/worlds", headers=PLAYER_AUTH).status_code == 403
    assert (
        client.get("/v1/worlds/harbor/characters/mira/debug", headers=PLAYER_AUTH).status_code
        == 403
    )
    assert (
        client.get("/v1/worlds/harbor/characters/mira/memories", headers=PLAYER_AUTH).status_code
        == 403
    )
    assert (
        client.get("/v1/worlds/harbor/characters/mira/knowledge", headers=PLAYER_AUTH).status_code
        == 403
    )
    assert client.post("/v1/worlds/harbor/ticks", json={}, headers=PLAYER_AUTH).status_code == 403
    assert (
        client.post(
            "/v1/worlds/harbor/actions",
            json={"actor_id": "mira", "action": {"type": "IDLE"}},
            headers=PLAYER_AUTH,
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/v1/worlds/harbor/interactions",
            json={"actor_id": "player", "target_id": "mira", "message": "Hello"},
            headers=PLAYER_AUTH,
        ).status_code
        == 200
    )
    public = client.get("/v1/worlds/harbor", headers=PLAYER_AUTH).text
    for private in ["beacon key", "raw_fact", "goals", "personality", "last_reasoning", ADMIN]:
        assert private not in public
    edges = client.get("/v1/worlds/harbor/relationships", headers=PLAYER_AUTH).json()
    assert all(e["source"] == "player" for e in edges)


def test_world_isolation_same_character_ids(client):
    create(client)
    before = create(client, "other")
    client.post(
        "/v1/worlds/harbor/characters/mira/memories", json={"content": "private isolated token"}
    ).raise_for_status()
    client.post("/v1/worlds/harbor/ticks", json={"count": 2}).raise_for_status()
    assert client.get("/v1/worlds/other").json() == before
    assert client.get("/v1/worlds/other/characters/mira/memories").json() == []
    assert client.get("/v1/worlds/other", headers=PLAYER_AUTH).status_code == 403


def test_revision_conflict(client):
    create(client)
    assert client.post("/v1/worlds/harbor/ticks", json={"expected_revision": 1}).status_code == 200
    assert client.post("/v1/worlds/harbor/ticks", json={"expected_revision": 1}).status_code == 409
    assert client.get("/v1/worlds/harbor").json()["tick"] == 1


def test_websocket_live_replay_and_resync(client):
    create(client)
    with client.websocket_connect("/v1/worlds/harbor/stream") as ws:
        ws.send_json({"type": "auth", "token": PLAYER})
        first = ws.receive_json()
        assert first["type"] == "snapshot" and first["sequence"] == 1
        assert ws.receive_json()["type"] == "ready"
        client.post("/v1/worlds/harbor/ticks", json={}).raise_for_status()
        while True:
            frame = ws.receive_json()
            if frame["type"] == "update":
                break
        assert frame["sequence"] == 2
        assert frame["update"]["state"]["tick"] == 1
    client.post("/v1/worlds/harbor/ticks", json={}).raise_for_status()
    with client.websocket_connect("/v1/worlds/harbor/stream") as ws:
        ws.send_json({"type": "auth", "token": PLAYER, "after": 1})
        assert [ws.receive_json()["sequence"] for _ in range(2)] == [2, 3]
        assert ws.receive_json()["type"] == "ready"
        ws.send_text("ping")
        assert ws.receive_json()["type"] == "pong"
    client.app.state.repository.history_limit = 1
    client.post("/v1/worlds/harbor/ticks", json={}).raise_for_status()
    with client.websocket_connect("/v1/worlds/harbor/stream") as ws:
        ws.send_json({"type": "auth", "token": PLAYER, "after": 1})
        assert ws.receive_json()["type"] == "resync"


@pytest.mark.parametrize(
    "token,world_id,origin",
    [("bad", "harbor", None), (PLAYER, "other", None), (ADMIN, "harbor", "https://evil.test")],
)
def test_websocket_access_denied(client, token, world_id, origin):
    create(client)
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(
            f"/v1/worlds/{world_id}/stream", headers={"origin": origin} if origin else {}
        ) as ws:
            ws.send_json({"type": "auth", "token": token})
            ws.receive_json()


def test_no_provider_proxy_or_credentials_schema(client):
    schema = client.get("/openapi.json").json()
    assert "/v1/worlds/{world_id}/actions" in schema["paths"]
    assert client.post("/api/proxy", json={"url": "http://localhost"}).status_code == 404
    assert "api_key" not in json.dumps(schema)


def test_fail_closed_configuration(tmp_path):
    with pytest.raises(ValueError):
        create_app(tmp_path, "short")
    with pytest.raises(ValueError):
        create_app(tmp_path, ADMIN, allowed_origins=["*"])


def test_exported_contract_matches_server(client):
    assert client.get("/openapi.json").json() == json.loads(
        Path("docs/api/openapi.json").read_text()
    )
