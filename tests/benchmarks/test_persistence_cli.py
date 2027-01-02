import json

import pytest

from benchmarks import persistence

SMALLEST = ["--workloads", "c10-m10-w1", "--samples", "1", "--cold-samples", "1"]


def test_smallest_workload_reports_every_phase_and_cleans_up(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    output = tmp_path / "report.json"
    persistence.main([*SMALLEST, "--work-dir", str(work), "--output", str(output)])
    report = json.loads(output.read_text(encoding="utf-8"))
    result = report["results"][0]
    assert report["environment"]["sqlite"]
    assert result["snapshot_bytes"] > 0
    for temperature in ("warm", "cold"):
        assert set(result[temperature]) == {"load", "save", "command"}
        assert all(phase["samples"] == 1 for phase in result[temperature].values())
    assert list(work.iterdir()) == []
    assert sorted(tmp_path.iterdir()) == [output, work]


def test_same_seed_builds_the_same_snapshot(tmp_path):
    sizes = [
        persistence.measure("c10-m10-w1", 1, 0, 7, tmp_path)["snapshot_bytes"] for _ in range(2)
    ]
    assert sizes[0] == sizes[1]


def test_percentiles_use_nearest_rank():
    summary = persistence.summarize(list(range(20, 0, -1)))
    assert summary == {"samples": 20, "p50_ms": 10, "p95_ms": 19}


@pytest.mark.parametrize("failing", ["time_once", "replace"])
def test_failure_keeps_the_existing_output(tmp_path, monkeypatch, failing):
    output = tmp_path / "report.json"
    output.write_bytes(b"earlier results")

    def fail(*args):
        raise OSError("boom")

    target = persistence if failing == "time_once" else persistence.os
    monkeypatch.setattr(target, failing, fail)
    with pytest.raises(OSError, match="boom"):
        persistence.main([*SMALLEST, "--output", str(output)])
    assert output.read_bytes() == b"earlier results"
    assert list(tmp_path.iterdir()) == [output]


@pytest.mark.parametrize("arguments", [["--samples", "0"], ["--workloads", "c1000-m10-w1"]])
def test_unbounded_requests_are_rejected(arguments, capsys):
    with pytest.raises(SystemExit) as stopped:
        persistence.main(arguments)
    assert stopped.value.code == 2
    assert capsys.readouterr().out == ""
