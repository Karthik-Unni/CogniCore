"""Real HTTP/WebSocket server, abrupt process exit, fresh interpreter, same data."""

import json
import os
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import httpx
from websockets.sync.client import connect

from examples.backend_demo import seed, verify


@contextmanager
def server(tmp_path, token, port):
    env = {
        **os.environ,
        "COGNICORE_ADMIN_TOKEN": token,
        "COGNICORE_STORAGE_DIR": str(tmp_path / "worlds"),
        "COGNICORE_PLAYER_TOKENS": "{}",
    }
    log = (tmp_path / f"server-{time.time_ns()}.log").open("w", encoding="utf-8")
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "cognicore.backend.app:create_app",
            "--factory",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--ws-max-size",
            "4096",
            "--log-level",
            "warning",
        ],
        cwd=Path(__file__).resolve().parents[1],
        env=env,
        stdout=log,
        stderr=log,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
    )
    try:
        with httpx.Client(
            base_url=f"http://127.0.0.1:{port}",
            headers={"Authorization": "Bearer " + token},
            timeout=10,
            trust_env=False,
        ) as client:
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise AssertionError("server exited during startup; inspect test server log")
                try:
                    if client.get("/health").status_code == 200:
                        break
                except httpx.TransportError:
                    time.sleep(0.1)
            else:
                raise AssertionError("server startup timeout")
            yield client
    finally:
        # Deliberately abrupt: prove committed state does not require shutdown hooks.
        process.kill()
        process.wait(timeout=10)
        log.close()


def test_full_process_restart_and_websocket_recovery(tmp_path):
    token = "restart-test-" + "a" * 32
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    url = f"ws://127.0.0.1:{port}/v1/worlds/harbor/stream"
    with server(tmp_path, token, port) as client:
        seed(client)
        before = client.get("/v1/worlds/harbor").json()
        debug = client.get("/v1/worlds/harbor/characters/mira/debug").json()
        memories = client.get("/v1/worlds/harbor/characters/orin/memories").json()
        with connect(url, proxy=None) as ws:
            ws.send(json.dumps({"type": "auth", "token": token}))
            assert json.loads(ws.recv(timeout=5))["state"] == before
    with server(tmp_path, token, port) as client:
        assert verify(client)["verified"]
        assert client.post("/v1/worlds/harbor/resume").json() == before
        assert client.get("/v1/worlds/harbor/characters/mira/debug").json() == debug
        assert client.get("/v1/worlds/harbor/characters/orin/memories").json() == memories
        client.post(
            "/v1/worlds/harbor/ticks", json={"expected_revision": before["revision"]}
        ).raise_for_status()
        with connect(url, proxy=None) as ws:
            ws.send(json.dumps({"type": "auth", "token": token, "after": before["revision"]}))
            update = json.loads(ws.recv(timeout=5))
            assert update["type"] == "update"
            assert update["sequence"] == before["revision"] + 1
            assert update["update"]["state"]["tick"] == 3
