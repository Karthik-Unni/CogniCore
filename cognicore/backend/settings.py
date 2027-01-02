"""Resolve backend configuration before opening storage or registering routes."""

import json
import os
import re
from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

from cognicore.persistence import WorldRepository

DEFAULT_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"


def _valid_token(token: object) -> bool:
    return isinstance(token, str) and len(token) >= 32 and not token.isspace()


def _players(
    players: Mapping[str, Mapping[str, str]] | None, admin: str
) -> dict[str, dict[str, str]]:
    if players is None:
        try:
            players = json.loads(os.environ.get("COGNICORE_PLAYER_TOKENS", "{}"))
        except (ValueError, RecursionError):
            raise ValueError("COGNICORE_PLAYER_TOKENS must be valid JSON") from None
    if not isinstance(players, Mapping):
        raise ValueError("COGNICORE_PLAYER_TOKENS must be a token-to-player mapping")

    validated = {}
    for token, binding in players.items():
        if not _valid_token(token) or token == admin:
            raise ValueError("COGNICORE_PLAYER_TOKENS requires distinct tokens of 32+ characters")
        if not isinstance(binding, Mapping) or set(binding) != {"world_id", "actor_id"}:
            raise ValueError("COGNICORE_PLAYER_TOKENS requires exactly world_id and actor_id")
        for key in ("world_id", "actor_id"):
            try:
                WorldRepository.validate_id(binding[key])
            except (TypeError, ValueError):
                raise ValueError(f"COGNICORE_PLAYER_TOKENS contains an invalid {key}") from None
        validated[token] = dict(binding)
    return validated


def _valid_origin(origin: str) -> bool:
    # urlsplit strips some control characters and validates ports only on access.
    if not origin.isprintable() or any(c in origin for c in "*?#@\\"):
        return False
    try:
        url = urlsplit(origin)
        host = url.hostname
        port = url.port
    except ValueError:
        return False
    if url.scheme not in ("http", "https") or not host or url.path or url.netloc.endswith(":"):
        return False
    if ":" in host:  # urlsplit validates bracketed IPv6 addresses.
        return url.netloc.lower() == f"[{host}]" + (f":{port}" if port is not None else "")
    return all(
        re.fullmatch(r"[a-z0-9_](?:[a-z0-9_-]{0,61}[a-z0-9_])?", label)
        for label in host.removesuffix(".").split(".")
    )


@dataclass(frozen=True)
class BackendSettings:
    storage_dir: Path
    admin_token: str = field(repr=False)
    player_tokens: dict[str, dict[str, str]] = field(repr=False)
    allowed_origins: tuple[str, ...]

    @classmethod
    def load(
        cls,
        *,
        storage_dir: str | os.PathLike[str] | None = None,
        admin_token: str | None = None,
        player_tokens: Mapping[str, Mapping[str, str]] | None = None,
        allowed_origins: Collection[str] | None = None,
    ) -> "BackendSettings":
        """Read only the environment values that the caller did not override."""
        if admin_token is None:
            admin_token = os.environ.get("COGNICORE_ADMIN_TOKEN", "")
        if not _valid_token(admin_token):
            raise ValueError("COGNICORE_ADMIN_TOKEN must contain at least 32 characters")
        players = _players(player_tokens, admin_token)

        if allowed_origins is None:
            raw = os.environ.get("COGNICORE_ALLOWED_ORIGINS", DEFAULT_ORIGINS)
            allowed_origins = raw.split(",") if raw.strip() else []
        if isinstance(allowed_origins, (str, bytes, Mapping)) or not isinstance(
            allowed_origins, Collection
        ):
            raise ValueError("COGNICORE_ALLOWED_ORIGINS must be a collection of origins")
        origins = []
        for origin in allowed_origins:
            if not isinstance(origin, str) or not _valid_origin(origin.strip()):
                raise ValueError("COGNICORE_ALLOWED_ORIGINS requires explicit HTTP(S) origins")
            origins.append(origin.strip())

        if storage_dir is None:
            storage_dir = os.environ.get("COGNICORE_STORAGE_DIR", ".data")
        if not isinstance(storage_dir, (str, os.PathLike)) or not str(storage_dir).strip():
            raise ValueError("COGNICORE_STORAGE_DIR must be a non-empty path")
        return cls(Path(storage_dir), admin_token, players, tuple(origins))
