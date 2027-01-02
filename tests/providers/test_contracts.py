"""Deterministic provider adapter contract tests for LLMClient and VectorStore embeddings.

All provider SDK modules (`openai`, `google.genai`, `anthropic`) and HTTP calls
(`requests.post`) are faked at their import boundary. An autouse fixture blocks
real sockets, HTTP sessions, and provider API-key environment variables so these
tests can never trigger live network traffic, paid calls, or credential lookups.
"""

from __future__ import annotations

import builtins
import json
import socket
import sys
import types
from collections.abc import Iterator
from types import SimpleNamespace
from typing import Any
from unittest.mock import Mock

import pytest
import requests

from cognicore.llm.client import LLMClient
from cognicore.rag.vector_store import SQLiteVectorStore

EXPECTED_MOCK_JSON = {
    "reasoning": "No configured action selected.",
    "plan": [],
    "action": {"type": "IDLE", "target": "", "metadata": {}},
}
EXPECTED_MOCK_TEXT = "No additional information is available."
CREDENTIAL_ENV_VARS = (
    "COGNICORE_API_KEY",
    "OPENAI_API_KEY",
    "GEMINI_API_KEY",
    "GOOGLE_API_KEY",
    "ANTHROPIC_API_KEY",
)


@pytest.fixture(autouse=True)
def block_network_and_credentials(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Guarantee zero real network activity and no inherited provider credentials."""

    attempts: list[str] = []

    def _forbid(operation: str) -> Any:
        def blocked(*args: Any, **kwargs: Any) -> Any:
            attempts.append(operation)
            raise AssertionError(f"Real network call forbidden in contract tests: {operation}")

        return blocked

    for var in CREDENTIAL_ENV_VARS:
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr(socket, "create_connection", _forbid("socket.create_connection"))
    monkeypatch.setattr(socket.socket, "connect", _forbid("socket.socket.connect"))
    monkeypatch.setattr(requests.sessions.Session, "request", _forbid("Session.request"))
    yield
    assert not attempts, f"Forbidden network attempts: {attempts}"


def _install_fake_openai(
    monkeypatch: pytest.MonkeyPatch,
    *,
    chat_create: Mock | None = None,
    embed_create: Mock | None = None,
) -> Mock:
    instance = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=chat_create or Mock())),
        embeddings=SimpleNamespace(create=embed_create or Mock()),
    )
    ctor = Mock(return_value=instance)
    fake_module = types.ModuleType("openai")
    fake_module.OpenAI = ctor  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "openai", fake_module)
    return ctor


def _install_fake_genai(
    monkeypatch: pytest.MonkeyPatch,
    *,
    generate_content: Mock | None = None,
    embed_content: Mock | None = None,
) -> Mock:
    instance = SimpleNamespace(
        models=SimpleNamespace(
            generate_content=generate_content or Mock(),
            embed_content=embed_content or Mock(),
        )
    )
    ctor = Mock(return_value=instance)
    fake_google = types.ModuleType("google")
    fake_genai = types.ModuleType("google.genai")
    fake_genai.Client = ctor  # type: ignore[attr-defined]
    fake_google.genai = fake_genai  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "google", fake_google)
    monkeypatch.setitem(sys.modules, "google.genai", fake_genai)
    return ctor


def _install_fake_anthropic(
    monkeypatch: pytest.MonkeyPatch,
    *,
    messages_create: Mock | None = None,
) -> Mock:
    instance = SimpleNamespace(messages=SimpleNamespace(create=messages_create or Mock()))
    ctor = Mock(return_value=instance)
    fake_module = types.ModuleType("anthropic")
    fake_module.Anthropic = ctor  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "anthropic", fake_module)
    return ctor


def _make_fake_http_response(
    *,
    payload: Any = None,
    json_error: Exception | None = None,
    status_error: Exception | None = None,
) -> Mock:
    response = Mock()
    if status_error is not None:
        response.raise_for_status.side_effect = status_error
    else:
        response.raise_for_status.return_value = None
    if json_error is not None:
        response.json.side_effect = json_error
    else:
        response.json.return_value = payload
    return response


def _block_module_imports(monkeypatch: pytest.MonkeyPatch, blocked: set[str]) -> None:
    real_import = builtins.__import__

    def _fake_import(name: str, *args: Any, **kwargs: Any) -> Any:
        if name in blocked or name.split(".")[0] in blocked:
            raise ModuleNotFoundError(f"Simulated missing dependency: {name}")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", _fake_import)


def test_mock_provider_is_deterministic_offline() -> None:
    client = LLMClient({"provider": "mock"})
    assert client.model == "mock-model"
    assert client.client is None
    assert client.generate("hello", "sys") == EXPECTED_MOCK_TEXT
    assert client.generate("different prompt", json_mode=False) == EXPECTED_MOCK_TEXT
    assert json.loads(client.generate("plan", json_mode=True)) == EXPECTED_MOCK_JSON
    assert client.degraded is False


def test_unsupported_provider_raises_value_error() -> None:
    with pytest.raises(ValueError, match="Unsupported LLM provider: unknown"):
        LLMClient({"provider": "unknown"})


@pytest.mark.parametrize(
    ("provider", "blocked_import"),
    [
        ("openai", "openai"),
        ("loomgpt", "openai"),
        ("gemini", "google"),
        ("claude", "anthropic"),
    ],
)
def test_unavailable_provider_sdk_raises_module_not_found(
    monkeypatch: pytest.MonkeyPatch, provider: str, blocked_import: str
) -> None:
    for mod in list(sys.modules):
        if mod == blocked_import or mod.startswith(f"{blocked_import}."):
            monkeypatch.delitem(sys.modules, mod, raising=False)
    _block_module_imports(monkeypatch, {blocked_import})

    with pytest.raises(ModuleNotFoundError, match=blocked_import):
        LLMClient({"provider": provider})


def test_openai_contract_success_empty_malformed_and_recovery(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    create = Mock(
        return_value=SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content='{"ok": true}'))]
        )
    )
    ctor = _install_fake_openai(monkeypatch, chat_create=create)

    client = LLMClient({"provider": "openai", "api_key": "fake-key", "timeout": 12})
    assert client.model == "gpt-4o-mini"
    ctor.assert_called_once_with(api_key="fake-key", base_url=None, timeout=12.0)

    assert client.generate("hello", system_instruction="be brief", json_mode=True) == '{"ok": true}'
    assert client.degraded is False
    assert create.call_args.kwargs == {
        "model": "gpt-4o-mini",
        "messages": [
            {"role": "system", "content": "be brief"},
            {"role": "user", "content": "hello"},
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0.7,
    }

    # Empty message.content is returned as-is by the current adapter contract.
    create.return_value = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=None))]
    )
    assert client.generate("empty") is None
    assert client.degraded is False

    # Malformed responses and timeouts fall back deterministically with degraded=True.
    for bad in (SimpleNamespace(choices=[]), SimpleNamespace(bad=True)):
        create.return_value = bad
        assert json.loads(client.generate("malformed", json_mode=True)) == EXPECTED_MOCK_JSON
        assert client.degraded is True

    create.side_effect = TimeoutError("timed out")
    assert client.generate("timeout") == EXPECTED_MOCK_TEXT
    assert client.degraded is True

    # Subsequent healthy response clears degraded flag.
    create.side_effect = None
    create.return_value = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="recovered"))]
    )
    assert client.generate("retry") == "recovered"
    assert client.degraded is False


def test_loomgpt_contract_defaults_and_failures(monkeypatch: pytest.MonkeyPatch) -> None:
    create = Mock(
        return_value=SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="local-reply"))]
        )
    )
    ctor = _install_fake_openai(monkeypatch, chat_create=create)

    client = LLMClient({"provider": "loomgpt"})
    assert client.model == "loomgpt-local"
    ctor.assert_called_once_with(
        api_key="loomgpt-private-key",
        base_url="http://localhost:8080/v1",
        timeout=30.0,
    )

    assert client.generate("ping", json_mode=False) == "local-reply"
    assert create.call_args.kwargs["response_format"] is None
    assert client.degraded is False

    create.return_value = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=""))]
    )
    assert client.generate("empty") == ""
    assert client.degraded is False

    create.return_value = SimpleNamespace(choices=[])
    assert json.loads(client.generate("malformed", json_mode=True)) == EXPECTED_MOCK_JSON
    assert client.degraded is True

    create.side_effect = RuntimeError("connection refused")
    assert client.generate("down") == EXPECTED_MOCK_TEXT
    assert client.degraded is True


def test_gemini_contract_success_empty_malformed_and_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    gen = Mock(return_value=SimpleNamespace(text='{"action": "WAVE"}'))
    ctor = _install_fake_genai(monkeypatch, generate_content=gen)

    client = LLMClient({"provider": "gemini", "api_key": "fake-key", "timeout": 15})
    assert client.model == "gemini-2.5-flash"
    ctor.assert_called_once_with(api_key="fake-key", http_options={"timeout": 15000})

    assert (
        client.generate("hi", system_instruction="stay calm", json_mode=True)
        == '{"action": "WAVE"}'
    )
    assert gen.call_args.kwargs == {
        "model": "gemini-2.5-flash",
        "contents": "hi",
        "config": {
            "system_instruction": "stay calm",
            "response_mime_type": "application/json",
        },
    }
    assert client.degraded is False

    # Empty text attribute returns None without fallback per current contract.
    gen.return_value = SimpleNamespace(text=None)
    assert client.generate("blocked") is None
    assert client.degraded is False

    # Malformed response object lacking .text triggers offline fallback.
    gen.return_value = object()
    assert json.loads(client.generate("malformed", json_mode=True)) == EXPECTED_MOCK_JSON
    assert client.degraded is True

    gen.side_effect = TimeoutError("gemini timeout")
    assert client.generate("timeout") == EXPECTED_MOCK_TEXT
    assert client.degraded is True


def test_claude_contract_success_empty_malformed_and_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    create = Mock(return_value=SimpleNamespace(content=[SimpleNamespace(text="claude-ok")]))
    ctor = _install_fake_anthropic(monkeypatch, messages_create=create)

    client = LLMClient({"provider": "claude", "api_key": "fake-key", "timeout": 20})
    assert client.model == "claude-3-5-sonnet-20240620"
    ctor.assert_called_once_with(api_key="fake-key", base_url=None, timeout=20.0)

    # Note: current adapter does not forward json_mode to Anthropic kwargs.
    assert client.generate("hello", system_instruction="sys", json_mode=True) == "claude-ok"
    assert create.call_args.kwargs == {
        "model": "claude-3-5-sonnet-20240620",
        "max_tokens": 4096,
        "messages": [{"role": "user", "content": "hello"}],
        "temperature": 0.7,
        "system": "sys",
    }
    assert client.degraded is False

    # Without system_instruction, the system kwarg is omitted.
    assert client.generate("plain") == "claude-ok"
    assert "system" not in create.call_args.kwargs

    # Empty text block returns "" directly; empty content list triggers fallback.
    create.return_value = SimpleNamespace(content=[SimpleNamespace(text="")])
    assert client.generate("blank") == ""
    assert client.degraded is False

    create.return_value = SimpleNamespace(content=[])
    assert json.loads(client.generate("malformed", json_mode=True)) == EXPECTED_MOCK_JSON
    assert client.degraded is True

    create.side_effect = requests.Timeout("claude timeout")
    assert client.generate("timeout") == EXPECTED_MOCK_TEXT
    assert client.degraded is True


def test_ollama_http_contract_success_empty_malformed_and_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    post = Mock(return_value=_make_fake_http_response(payload={"response": "ollama-reply"}))
    monkeypatch.setattr("cognicore.llm.client.requests.post", post)

    client = LLMClient({"provider": "ollama", "timeout": 9})
    assert client.model == "llama3"
    assert client.client == "http://localhost:11434"

    assert client.generate("hello", system_instruction="short", json_mode=True) == "ollama-reply"
    assert post.call_args.args == ("http://localhost:11434/api/generate",)
    assert post.call_args.kwargs == {
        "json": {
            "model": "llama3",
            "prompt": "hello",
            "stream": False,
            "options": {"temperature": 0.7},
            "system": "short",
            "format": "json",
        },
        "timeout": 9.0,
    }
    assert client.degraded is False

    # Missing "response" key returns empty string under current contract.
    post.return_value = _make_fake_http_response(payload={})
    assert client.generate("empty") == ""
    assert client.degraded is False

    # Non-dict JSON body, invalid JSON, HTTP error, and timeout fall back cleanly.
    post.return_value = _make_fake_http_response(payload=["not", "a", "dict"])
    assert json.loads(client.generate("list", json_mode=True)) == EXPECTED_MOCK_JSON
    assert client.degraded is True

    post.return_value = _make_fake_http_response(json_error=ValueError("invalid json"))
    assert client.generate("bad-json") == EXPECTED_MOCK_TEXT
    assert client.degraded is True

    post.return_value = _make_fake_http_response(
        status_error=requests.HTTPError("503 Service Unavailable")
    )
    assert client.generate("http-503") == EXPECTED_MOCK_TEXT
    assert client.degraded is True

    post.side_effect = requests.Timeout("read timed out")
    assert client.generate("timeout") == EXPECTED_MOCK_TEXT
    assert client.degraded is True


def test_embedding_contracts_dimensions_failures_and_tfidf_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # OpenAI embedding success, malformed shape, and exception fallback.
    openai_embed = Mock(return_value=SimpleNamespace(data=[SimpleNamespace(embedding=[0.1, 0.2])]))
    _install_fake_openai(monkeypatch, embed_create=openai_embed)
    openai_client = LLMClient({"provider": "openai", "api_key": "fake-key"})

    with SQLiteVectorStore(":memory:", openai_client) as store:
        assert store._get_api_embedding("courtyard") == [0.1, 0.2]
        assert openai_embed.call_args.kwargs == {
            "model": "text-embedding-3-small",
            "input": ["courtyard"],
        }

        openai_embed.return_value = SimpleNamespace(data=[])
        assert store._get_api_embedding("malformed") is None

        openai_embed.side_effect = TimeoutError("embed timeout")
        assert store._get_api_embedding("timeout") is None

    # Gemini embedding success, custom model, malformed shape, and dimension mismatch fallback.
    gemini_embed = Mock(
        return_value=SimpleNamespace(embeddings=[SimpleNamespace(values=[1.0, 0.0, 0.0])])
    )
    _install_fake_genai(monkeypatch, embed_content=gemini_embed)
    gemini_client = LLMClient(
        {"provider": "gemini", "api_key": "fake-key", "embedding_model": "custom-embed"}
    )

    with SQLiteVectorStore(":memory:", gemini_client) as store:
        store.add_memory("m1", "npc", "courtyard lantern", 5, {}, 1.0, ["world"])
        assert gemini_embed.call_args.kwargs == {
            "model": "custom-embed",
            "contents": "courtyard lantern",
        }

        # Matching dimension uses cosine similarity.
        gemini_embed.return_value = SimpleNamespace(
            embeddings=[SimpleNamespace(values=[1.0, 0.0, 0.0])]
        )
        matched = store.query_memories("npc", "lantern", k=1)
        assert matched[0]["id"] == "m1"
        assert matched[0]["score"] == pytest.approx(1.0)

        # Dimension mismatch falls back to TF-IDF instead of crashing.
        gemini_embed.return_value = SimpleNamespace(embeddings=[SimpleNamespace(values=[1.0, 0.0])])
        fallback = store.query_memories("npc", "lantern", k=1)
        assert fallback[0]["id"] == "m1"
        assert fallback[0]["score"] > 0.0

        # Malformed shape returns None.
        gemini_embed.return_value = SimpleNamespace(embeddings=[])
        assert store._get_api_embedding("empty") is None

        # Non-finite or mismatched direct cosine similarity fails explicitly.
        with pytest.raises(ValueError, match="embedding dimensions"):
            store._cosine_similarity([1.0, float("nan")], [1.0, 0.0])
        with pytest.raises(ValueError, match="embedding dimensions"):
            store._cosine_similarity([1.0], [1.0, 2.0])

    # Providers without embedding adapters always return None offline.
    for provider in ("mock", "ollama"):
        client = LLMClient({"provider": provider})
        with SQLiteVectorStore(":memory:", client) as store:
            assert store._get_api_embedding("hello") is None

    _install_fake_openai(monkeypatch)
    with SQLiteVectorStore(":memory:", LLMClient({"provider": "loomgpt"})) as store:
        assert store._get_api_embedding("hello") is None

    _install_fake_anthropic(monkeypatch)
    with SQLiteVectorStore(":memory:", LLMClient({"provider": "claude"})) as store:
        assert store._get_api_embedding("hello") is None
