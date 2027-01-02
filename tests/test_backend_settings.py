import json
import traceback
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from cognicore.backend.app import create_app
from cognicore.backend.settings import BackendSettings

ADMIN = "admin-canary-" + "a" * 32
PLAYER = "player-canary-" + "b" * 32
BINDING = {"world_id": "harbor", "actor_id": "player"}


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    for key in ("ADMIN_TOKEN", "PLAYER_TOKENS", "ALLOWED_ORIGINS", "STORAGE_DIR"):
        monkeypatch.delenv("COGNICORE_" + key, raising=False)


def assert_redacted(error):
    diagnostic = "".join(traceback.format_exception(error))
    assert "canary" not in diagnostic


def test_defaults():
    settings = BackendSettings.load(admin_token=ADMIN)
    assert settings.storage_dir == Path(".data")
    assert settings.player_tokens == {}
    assert settings.allowed_origins == ("http://localhost:5173", "http://127.0.0.1:5173")


def test_blank_storage_does_not_silently_use_working_directory(monkeypatch):
    monkeypatch.setenv("COGNICORE_STORAGE_DIR", "")
    with pytest.raises(ValueError, match="COGNICORE_STORAGE_DIR"):
        BackendSettings.load(admin_token=ADMIN)


def test_environment_settings_and_credential_redaction(tmp_path, monkeypatch):
    monkeypatch.setenv("COGNICORE_ADMIN_TOKEN", ADMIN)
    monkeypatch.setenv("COGNICORE_STORAGE_DIR", str(tmp_path))
    monkeypatch.setenv("COGNICORE_PLAYER_TOKENS", json.dumps({PLAYER: BINDING}))
    monkeypatch.setenv("COGNICORE_ALLOWED_ORIGINS", "https://app.example.org, http://[::1]:5173")
    settings = BackendSettings.load()
    assert settings.storage_dir == tmp_path
    assert settings.allowed_origins == ("https://app.example.org", "http://[::1]:5173")
    assert settings.player_tokens == {PLAYER: BINDING}
    assert ADMIN not in repr(settings)
    assert PLAYER not in repr(settings)
    with TestClient(create_app()) as client:
        response = client.get(
            "/v1/worlds",
            headers={"Authorization": f"Bearer {PLAYER}", "Origin": "https://app.example.org"},
        )
        assert response.status_code == 403
        assert response.headers["access-control-allow-origin"] == "https://app.example.org"
        assert (
            client.get("/v1/worlds", headers={"Authorization": f"Bearer {ADMIN}"}).status_code
            == 200
        )


def test_explicit_invalid_settings_are_not_replaced_by_valid_environment(monkeypatch):
    monkeypatch.setenv("COGNICORE_ADMIN_TOKEN", ADMIN)
    with pytest.raises(ValueError, match="COGNICORE_ADMIN_TOKEN"):
        BackendSettings.load(admin_token="short")
    with pytest.raises(ValueError, match="COGNICORE_PLAYER_TOKENS"):
        BackendSettings.load(player_tokens={PLAYER: None})
    with pytest.raises(ValueError, match="COGNICORE_ALLOWED_ORIGINS"):
        BackendSettings.load(allowed_origins=["https://example.org/path"])


@pytest.mark.parametrize("value", [None, "short-canary", " " * 32])
def test_missing_or_invalid_admin_token(tmp_path, monkeypatch, value):
    if value is not None:
        monkeypatch.setenv("COGNICORE_ADMIN_TOKEN", value)
    with pytest.raises(ValueError, match="COGNICORE_ADMIN_TOKEN") as error:
        create_app(tmp_path)
    assert_redacted(error.value)


@pytest.mark.parametrize(
    "raw",
    [
        '{"' + PLAYER + '":',
        "null",
        "[]",
        json.dumps({ADMIN: BINDING}),
        json.dumps({"short-canary": BINDING}),
        json.dumps({PLAYER: None}),
        json.dumps({PLAYER: ["world_id", "actor_id"]}),
        json.dumps({PLAYER: {"world_id": "harbor"}}),
        json.dumps({PLAYER: dict(BINDING, extra=True)}),
        json.dumps({PLAYER: dict(BINDING, actor_id=42)}),
        json.dumps({PLAYER: dict(BINDING, world_id="../canary")}),
    ],
)
def test_invalid_player_configuration(tmp_path, monkeypatch, raw):
    monkeypatch.setenv("COGNICORE_PLAYER_TOKENS", raw)
    with pytest.raises(ValueError, match="COGNICORE_PLAYER_TOKENS") as error:
        create_app(tmp_path, ADMIN)
    assert_redacted(error.value)
    assert not (tmp_path / "worlds.sqlite3").exists()


@pytest.mark.parametrize(
    "origin",
    [
        "*",
        "https://*.example.org",
        "https://example.org,",
        "localhost:5173",
        "ftp://example.org",
        "https://",
        "https://bad host",
        "https://example.org:65536",
        "https://example.org:canary",
        "https://example.org/path",
        "https://example.org?token=" + ADMIN,
        "https://example.org#fragment",
        "https://user:" + PLAYER + "@example.org",
        "http://[canary]",
    ],
)
def test_invalid_origins_fail_before_opening_storage(tmp_path, monkeypatch, origin):
    monkeypatch.setenv("COGNICORE_ALLOWED_ORIGINS", origin)
    with pytest.raises(ValueError, match="COGNICORE_ALLOWED_ORIGINS") as error:
        create_app(tmp_path, ADMIN)
    assert_redacted(error.value)
    assert not (tmp_path / "worlds.sqlite3").exists()


def test_underscore_hostname_allows_only_the_configured_origin(tmp_path, monkeypatch):
    origin = "http://web_app:5173"
    monkeypatch.setenv("COGNICORE_ALLOWED_ORIGINS", origin)
    with TestClient(create_app(tmp_path, ADMIN)) as client:
        headers = {"Access-Control-Request-Method": "GET", "Origin": origin}
        response = client.options("/v1/worlds", headers=headers)
        assert response.headers["access-control-allow-origin"] == origin
        headers["Origin"] = "http://web-app:5173"
        assert client.options("/v1/worlds", headers=headers).status_code == 400


@pytest.mark.parametrize("raw", ["", "   "])
def test_blank_origins_disable_browser_access(tmp_path, monkeypatch, raw):
    monkeypatch.setenv("COGNICORE_ALLOWED_ORIGINS", raw)
    assert BackendSettings.load(admin_token=ADMIN).allowed_origins == ()
    with TestClient(create_app(tmp_path, ADMIN)) as client:
        response = client.options(
            "/v1/worlds",
            headers={"Access-Control-Request-Method": "GET", "Origin": "http://localhost:5173"},
        )
        assert response.status_code == 400
        assert "access-control-allow-origin" not in response.headers


def test_explicit_arguments_take_precedence(tmp_path, monkeypatch):
    monkeypatch.setenv("COGNICORE_STORAGE_DIR", str(tmp_path / "unused"))
    monkeypatch.setenv("COGNICORE_ADMIN_TOKEN", "short")
    monkeypatch.setenv("COGNICORE_PLAYER_TOKENS", "invalid json")
    monkeypatch.setenv("COGNICORE_ALLOWED_ORIGINS", "*")
    app = create_app(tmp_path, ADMIN, {}, [])
    assert app.state.repository.directory == tmp_path.resolve()
    with TestClient(app) as client:
        response = client.get(
            "/v1/worlds",
            headers={"Authorization": f"Bearer {ADMIN}", "Origin": "http://localhost:5173"},
        )
        assert response.status_code == 200
        assert "access-control-allow-origin" not in response.headers
