import json
import sqlite3
from contextlib import closing

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from cognicore import errors, persistence
from cognicore.backend.app import create_app
from cognicore.contracts import WorldDefinition
from cognicore.errors import Conflict, InvalidWorldState, RepositoryError, WorldNotFound
from cognicore.persistence import WorldRepository
from cognicore.rag.vector_store import SQLiteVectorStore
from cognicore.simulation.orchestrator import SimulationOrchestrator
from cognicore.world.environment import World

ADMIN = "a" * 40


@pytest.fixture
def repo(tmp_path):
    repo = WorldRepository(tmp_path)
    with SQLiteVectorStore(":memory:") as store:
        repo.commit(SimulationOrchestrator(World(WorldDefinition(id="test"))), store, 0, "created")
    repo.mutate("test", step, "tick")
    return repo


def step(simulation, store):
    simulation.step()


def rows(repo):
    with closing(sqlite3.connect(repo.path)) as db:
        return (
            db.execute("SELECT * FROM worlds ORDER BY id").fetchall(),
            db.execute("SELECT * FROM updates ORDER BY world_id, sequence").fetchall(),
        )


def store_raw(repo, sql, *values):
    with closing(sqlite3.connect(repo.path)) as db, db:
        assert db.execute(sql, values).rowcount > 0


def edited_snapshot(repo, **changes):
    (_, _, payload), *_ = rows(repo)[0]
    return json.dumps({**json.loads(payload), **changes})


def test_public_imports_and_base_classes():
    assert persistence.Conflict is errors.Conflict
    for error, previous in (
        (Conflict, ValueError),
        (WorldNotFound, KeyError),
        (InvalidWorldState, ValueError),
    ):
        assert issubclass(error, previous)
        assert issubclass(error, RepositoryError)
    # None of them can be mistaken for another one.
    assert not issubclass(Conflict, InvalidWorldState)
    assert not issubclass(InvalidWorldState, Conflict)
    assert not issubclass(WorldNotFound, ValueError)


@pytest.mark.parametrize("caught", [WorldNotFound, KeyError, RepositoryError])
@pytest.mark.parametrize(
    "call",
    [
        lambda repo: repo.load("missing"),
        lambda repo: repo.replay("missing", 0),
        lambda repo: repo.mutate("missing", step, "tick"),
    ],
)
def test_missing_world(repo, call, caught):
    before = rows(repo)
    with pytest.raises(caught) as error:
        call(repo)
    assert type(error.value) is WorldNotFound
    assert error.value.args == ("missing",)
    assert rows(repo) == before


@pytest.mark.parametrize("caught", [Conflict, ValueError, RepositoryError])
def test_conflict_leaves_stored_state_unchanged(repo, caught):
    before = rows(repo)
    with pytest.raises(caught) as error:
        repo.mutate("test", step, "tick", expected_revision=1)
    assert type(error.value) is Conflict

    with SQLiteVectorStore(":memory:") as store:
        stale = SimulationOrchestrator(World(WorldDefinition(id="test")))
        with pytest.raises(caught) as error:
            repo.commit(stale, store, 1, "stale")
    assert type(error.value) is Conflict
    assert rows(repo) == before


@pytest.mark.parametrize("caught", [InvalidWorldState, ValueError, RepositoryError])
@pytest.mark.parametrize("payload", ["", "not JSON", "{}", '{"private": "value"}'])
def test_malformed_snapshot_leaves_stored_state_unchanged(repo, payload, caught):
    store_raw(repo, "UPDATE worlds SET snapshot=?", payload)
    before = rows(repo)
    for call in (
        lambda: repo.load("test"),
        lambda: repo.replay("test", 0),
        lambda: repo.mutate("test", step, "tick"),
    ):
        with pytest.raises(caught) as error:
            call()
        assert type(error.value) is InvalidWorldState
        assert isinstance(error.value.__cause__, ValidationError)
        assert str(error.value) == "stored world snapshot is malformed"
    assert rows(repo) == before


def test_snapshot_of_another_revision_or_world(repo):
    definition = json.loads(edited_snapshot(repo))["definition"]
    for payload in (
        edited_snapshot(repo, revision=7),
        edited_snapshot(repo, definition={**definition, "id": "other"}),
    ):
        store_raw(repo, "UPDATE worlds SET snapshot=?", payload)
        before = rows(repo)
        for call in (lambda: repo.load("test"), lambda: repo.mutate("test", step, "tick")):
            with pytest.raises(InvalidWorldState, match="identity/revision mismatch"):
                call()
        assert rows(repo) == before


def test_malformed_update(repo):
    store_raw(repo, "UPDATE updates SET payload='{}' WHERE sequence=1")
    before = rows(repo)
    with pytest.raises(InvalidWorldState, match="stored world update is malformed"):
        repo.replay("test", 0)
    assert rows(repo) == before
    # Only the events that are asked for are read.
    assert [update.sequence for update in repo.replay("test", 1)[1]] == [2]


def test_caller_mistakes_are_not_repository_errors(repo):
    def fail(simulation, store):
        raise ValueError("from the operation")

    repo.max_snapshot_bytes = 100
    for call in (
        lambda: repo.load("../outside"),
        lambda: repo.mutate("test", step, "tick"),
        lambda: repo.mutate("test", fail, "tick"),
    ):
        with pytest.raises(ValueError) as error:
            call()
        assert not isinstance(error.value, RepositoryError)


def test_api_responses_are_unchanged(repo):
    headers = {"Authorization": f"Bearer {ADMIN}"}
    with TestClient(create_app(repo.directory, ADMIN), headers=headers) as client:
        missing = client.get("/v1/worlds/missing")
        conflict = client.post("/v1/worlds/test/save", json={"expected_revision": 1})
        store_raw(repo, "UPDATE worlds SET snapshot='{}'")
        malformed = client.get("/v1/worlds/test")
    assert (missing.status_code, missing.json()) == (
        404,
        {"detail": "world or character not found"},
    )
    assert (conflict.status_code, conflict.json()) == (
        409,
        {"detail": "world revision changed; reload before retrying"},
    )
    assert (malformed.status_code, malformed.json()) == (
        422,
        {"detail": "invalid command or state"},
    )
