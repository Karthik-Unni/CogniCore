from types import SimpleNamespace

import pytest

from cognicore.rag.vector_store import SQLiteVectorStore, StoreClosedError


def add(store, memory_id="m1"):
    store.add_memory(memory_id, "alice", "found a brass key", 5, {}, 1.0, [])


@pytest.fixture(params=["memory", "file"])
def db_path(request, tmp_path):
    return ":memory:" if request.param == "memory" else str(tmp_path / "memories.db")


@pytest.mark.parametrize(
    "use",
    [
        lambda store: add(store, "m2"),
        lambda store: store.query_memories("alice", "key"),
        lambda store: store.query_memories("alice", "key", k=0),
        lambda store: store.list_memories(),
        lambda store: store.update_metadata("m1", "alice", {}),
        lambda store: store.import_memories([]),
        lambda store: store.clear(),
    ],
    ids=["add", "query", "query-zero", "list", "update", "import", "clear"],
)
def test_access_after_context_exit_raises(db_path, use):
    with SQLiteVectorStore(db_path) as store:
        add(store)
    with pytest.raises(StoreClosedError, match="memory store is closed"):
        use(store)


def test_repeated_close_is_safe(db_path):
    store = SQLiteVectorStore(db_path)
    store.close()
    store.close()
    with pytest.raises(StoreClosedError):
        store.list_memories()


def test_closing_keeps_file_data(tmp_path):
    path = str(tmp_path / "memories.db")
    with SQLiteVectorStore(path) as store:
        add(store)
    with SQLiteVectorStore(path) as reopened:
        assert [m["id"] for m in reopened.list_memories()] == ["m1"]


def test_closed_store_makes_no_embedding_request():
    calls = []
    client = SimpleNamespace(
        provider="openai",
        client=SimpleNamespace(
            embeddings=SimpleNamespace(create=lambda **kwargs: calls.append(kwargs))
        ),
    )
    store = SQLiteVectorStore(":memory:", client)
    store.close()
    with pytest.raises(StoreClosedError):
        add(store)
    with pytest.raises(StoreClosedError):
        store.query_memories("alice", "key")
    assert calls == []


def test_limits(db_path):
    with SQLiteVectorStore(db_path) as store:
        add(store)
        with pytest.raises(ValueError, match="limit must be nonnegative"):
            store.list_memories(limit=-1)
        with pytest.raises(ValueError, match="k must be nonnegative"):
            store.query_memories("alice", "key", k=-1)
        assert store.list_memories(limit=0) == []
        assert store.query_memories("alice", "key", k=0) == []
        assert len(store.list_memories()) == 1
