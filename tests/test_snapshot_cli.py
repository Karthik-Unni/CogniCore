import json
import subprocess
import sys

import pytest

from cognicore.contracts import WorldDefinition
from cognicore.inspect_snapshot import main
from cognicore.memory.memory_types import MemoryType
from cognicore.rag.vector_store import SQLiteVectorStore
from cognicore.rumors.rumor_system import Rumor
from cognicore.simulation.orchestrator import SimulationOrchestrator
from cognicore.state import CharacterDefinition, capture
from cognicore.world.environment import World

CANARIES = [
    "canary-memory",
    "canary-secret",
    "canary-clue",
    "canary-rumor",
    "canary-goal",
    "canary-metadata",
    "canary-reasoning",
    "canary-flag",
]


@pytest.fixture
def exported(tmp_path):
    with SQLiteVectorStore(":memory:") as store:
        sim = SimulationOrchestrator(World(WorldDefinition(id="test", locations=["hub"])))
        for key in ["a", "b"]:
            spec = CharacterDefinition(
                id=key,
                name=key.upper(),
                goals=[{"id": "g", "description": "canary-goal"}],
                metadata={"role": "Guard", "note": "canary-metadata"},
            )
            sim.register_character(spec.build(store))
        agent = sim.agents["a"]
        agent.memory.add_memory("canary-memory", MemoryType.EPISODIC)
        agent.memory.add_secret("canary-secret", 0.9, 0.9, 0, [])
        agent.rumors.known_rumors["r"] = Rumor(
            id="r", content="canary-rumor", origin_agent_id="b", about_agent_id="b", timestamp=0
        )
        agent.last_reasoning = "canary-reasoning"
        sim.world.add_clue("hub", "c", "Clue", "canary-clue", "b")
        sim.world.flags["note"] = "canary-flag"
        data = capture(sim, store).model_dump(mode="json")
        public = sim.public_view().model_dump(mode="json")
    path = tmp_path / "world.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path, data, public


def test_default_output_is_the_public_view(exported, capsys, tmp_path, monkeypatch):
    path, _, public = exported
    before = path.read_bytes()
    monkeypatch.chdir(tmp_path)
    main([str(path)])
    output = capsys.readouterr()
    assert json.loads(output.out) == public
    assert output.err == ""
    assert not [canary for canary in CANARIES if canary in output.out]
    assert path.read_bytes() == before
    assert list(tmp_path.iterdir()) == [path]


def test_private_debug_prints_everything_and_warns(exported, capsys):
    path, data, _ = exported
    before = path.read_bytes()
    main([str(path), "--private-debug"])
    output = capsys.readouterr()
    assert json.loads(output.out) == data
    assert all(canary in output.out for canary in CANARIES)
    assert "private" in output.err
    assert path.read_bytes() == before


def _wrong_version(data):
    data["schema_version"] = 2


def _bad_memory(data):
    data["memories"][0]["importance"] = 99


def _bad_memory_type(data):
    data["memories"][0]["metadata"]["memory_type"] = "canary-type"


def _bad_rng(data):
    data["rng_state"] = [3, [1], None]


def _negative_rng(data):
    data["rng_state"] = [3, [-1] * 625, None]


def _orphaned_memory(data):
    data["memories"][0]["agent_id"] = "nobody"


@pytest.mark.parametrize("flags", [[], ["--private-debug"]])
@pytest.mark.parametrize(
    "change,reason",
    [
        (_wrong_version, "schema_version: literal_error"),
        (_bad_memory, "memories.0.importance: less_than_equal"),
        (_bad_memory_type, "memories.0.memory_type: enum"),
        (_bad_rng, "state vector"),
        (_orphaned_memory, "orphaned memory"),
        (_negative_rng, "invalid snapshot: OverflowError"),
    ],
)
def test_invalid_snapshot_is_rejected_without_leaking(exported, capsys, change, reason, flags):
    path, data, _ = exported
    change(data)
    path.write_text(json.dumps(data), encoding="utf-8")
    before = path.read_bytes()
    with pytest.raises(SystemExit) as stopped:
        main([str(path), *flags])
    output = capsys.readouterr()
    assert stopped.value.code == 2
    assert output.out == ""
    assert reason in output.err
    assert "canary" not in output.err
    assert path.read_bytes() == before


def test_malformed_json_is_rejected_without_leaking(tmp_path, capsys):
    path = tmp_path / "world.json"
    path.write_bytes(b'{"memories": "canary-secret"')
    with pytest.raises(SystemExit) as stopped:
        main([str(path)])
    output = capsys.readouterr()
    assert stopped.value.code == 2
    assert output.out == ""
    assert "Invalid JSON" in output.err
    assert "canary" not in output.err
    assert path.read_bytes() == b'{"memories": "canary-secret"'


def test_missing_file_is_not_created(tmp_path, capsys):
    path = tmp_path / "missing.json"
    with pytest.raises(SystemExit) as stopped:
        main([str(path)])
    assert stopped.value.code == 2
    assert "cannot read" in capsys.readouterr().err
    assert not path.exists()


def test_runs_as_a_module(exported):
    path, _, public = exported
    before = path.read_bytes()
    done = subprocess.run(
        [sys.executable, "-m", "cognicore.inspect_snapshot", str(path)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(done.stdout) == public
    assert done.stderr == ""
    assert path.read_bytes() == before
