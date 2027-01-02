"""Atomic, validated world snapshots and a bounded durable update stream."""

import json
import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from pydantic import ValidationError

from cognicore.contracts import Update
from cognicore.errors import Conflict, InvalidWorldState, WorldNotFound
from cognicore.state import Snapshot, capture, restore


def _parse_stored(model, payload):
    try:
        return model.model_validate_json(payload)
    except ValidationError as exc:
        # The cause has the details. The message must not repeat stored values.
        raise InvalidWorldState(f"stored world {model.__name__.lower()} is malformed") from exc


class WorldRepository:
    def __init__(self, directory, history_limit=100, max_snapshot_bytes=16_000_000):
        self.directory = Path(directory).resolve()
        self.directory.mkdir(parents=True, exist_ok=True)
        self.path = self.directory / "worlds.sqlite3"
        if self.path.is_symlink():
            raise ValueError("world database must not be a symbolic link")
        self.history_limit = history_limit
        self.max_snapshot_bytes = max_snapshot_bytes
        with self.connection() as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, 1):
                raise ValueError("unsupported database version")
            db.execute("PRAGMA journal_mode=WAL")
            db.execute(
                "CREATE TABLE IF NOT EXISTS worlds (id TEXT PRIMARY KEY, revision INTEGER NOT NULL, snapshot TEXT NOT NULL)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS updates (world_id TEXT NOT NULL, sequence INTEGER NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(world_id, sequence))"
            )
            db.execute("PRAGMA user_version=1")

    @contextmanager
    def connection(self):
        db = sqlite3.connect(self.path, timeout=10)
        try:
            db.execute("PRAGMA synchronous=FULL")
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def validate_id(world_id):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", world_id):
            raise ValueError("invalid world ID")

    def list_worlds(self):
        with self.connection() as db:
            return [row[0] for row in db.execute("SELECT id FROM worlds ORDER BY id")]

    def load(self, world_id):
        self.validate_id(world_id)
        with self.connection() as db:
            row = db.execute(
                "SELECT revision,snapshot FROM worlds WHERE id=?", (world_id,)
            ).fetchone()
        if row is None:
            raise WorldNotFound(world_id)
        snapshot = _parse_stored(Snapshot, row[1])
        if snapshot.definition.id != world_id or snapshot.revision != row[0]:
            raise InvalidWorldState("stored world identity/revision mismatch")
        return snapshot

    def commit(self, simulation, store, expected_revision, kind):
        world_id = simulation.world.id
        self.validate_id(world_id)
        snapshot = capture(simulation, store)
        snapshot.revision = expected_revision + 1
        # Revalidate nested values and reject all non-JSON state before touching disk.
        payload = json.dumps(snapshot.model_dump(mode="json"), allow_nan=False)
        if len(payload.encode()) > self.max_snapshot_bytes:
            raise ValueError("world snapshot capacity exceeded")
        snapshot = Snapshot.model_validate_json(payload)
        view = simulation.public_view()
        view.revision = snapshot.revision
        update = Update(world_id=world_id, sequence=snapshot.revision, type=kind, state=view)
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT revision FROM worlds WHERE id=?", (world_id,)).fetchone()
            actual = row[0] if row else 0
            if actual != expected_revision:
                raise Conflict("world revision changed; reload before retrying")
            db.execute(
                "INSERT INTO worlds VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET revision=excluded.revision,snapshot=excluded.snapshot",
                (world_id, snapshot.revision, payload),
            )
            db.execute(
                "INSERT INTO updates VALUES(?,?,?)",
                (world_id, update.sequence, update.model_dump_json()),
            )
            db.execute(
                "DELETE FROM updates WHERE world_id=? AND sequence<=?",
                (world_id, update.sequence - self.history_limit),
            )
        simulation.revision = snapshot.revision
        return update

    def mutate(self, world_id, operation, kind, expected_revision=None):
        snapshot = self.load(world_id)
        if expected_revision is not None and snapshot.revision != expected_revision:
            raise Conflict("world revision changed; reload before retrying")
        simulation, store = restore(snapshot)
        try:
            result = operation(simulation, store)
            update = self.commit(simulation, store, snapshot.revision, kind)
            return result, update
        finally:
            store.close()

    def replay(self, world_id, after):
        # One read transaction gives the caller a coherent snapshot and event window.
        self.validate_id(world_id)
        with self.connection() as db:
            db.execute("BEGIN")
            row = db.execute("SELECT snapshot FROM worlds WHERE id=?", (world_id,)).fetchone()
            if row is None:
                raise WorldNotFound(world_id)
            snapshot = _parse_stored(Snapshot, row[0])
            rows = db.execute(
                "SELECT payload FROM updates WHERE world_id=? AND sequence>? ORDER BY sequence",
                (world_id, after),
            ).fetchall()
        updates = [_parse_stored(Update, row[0]) for row in rows]
        valid = 0 <= after <= snapshot.revision and (
            after == snapshot.revision or (updates and updates[0].sequence == after + 1)
        )
        return snapshot, updates, bool(valid)
