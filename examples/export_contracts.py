"""Regenerate the checked-in integration contracts from the actual Python models."""

import json
import secrets
import tempfile
from pathlib import Path

from cognicore.backend.app import create_app
from cognicore.backend.schemas import SocketAuth
from cognicore.contracts import StreamFrame
from cognicore.state import Snapshot


def export(directory="docs/api"):
    target = Path(directory)
    target.mkdir(parents=True, exist_ok=True)
    Path(".data").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=".data") as storage:
        app = create_app(storage, secrets.token_urlsafe(32), player_tokens={})
        schemas = {
            "openapi": app.openapi(),
            "stream-frame.schema": StreamFrame.model_json_schema(),
            "stream-auth.schema": SocketAuth.model_json_schema(),
            "snapshot-v1.schema": Snapshot.model_json_schema(),
        }
        for name, schema in schemas.items():
            (target / f"{name}.json").write_text(
                json.dumps(schema, indent=2) + "\n", encoding="utf-8"
            )


if __name__ == "__main__":
    export()
