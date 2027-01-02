"""Reproducible world persistence benchmarks.

    python -m benchmarks.persistence
    python -m benchmarks.persistence --workloads c10-m10-w1 c100-m10-w1 --output results.json

A workload name gives characters per world, memories per character and worlds in the database.
Three phases are timed with ``time.perf_counter``:

- ``load``: ``WorldRepository.load`` followed by ``restore``
- ``save``: ``WorldRepository.commit`` of an already restored world
- ``command``: ``WorldRepository.mutate`` with one TALK action (load, restore, act, commit)

Warm samples run in one process after an untimed warm-up. Each cold sample is the first call of
its phase in a new process; interpreter start-up and imports are not timed, and the operating
system's file cache is not dropped. Every sample starts from a fresh copy of the same database,
in a temporary directory that is removed afterwards, and uses the last world in it.

Results depend on the machine and disk, so there is no pass or fail threshold. p50 and p95 are
nearest-rank percentiles; with fewer than 20 samples p95 is the slowest sample.
"""

import argparse
import json
import math
import multiprocessing
import os
import platform
import random
import shutil
import sqlite3
import tempfile
import time
from pathlib import Path

import pydantic

import cognicore
from cognicore import (
    Action,
    CharacterDefinition,
    SimulationOrchestrator,
    SQLiteVectorStore,
    World,
    WorldDefinition,
    WorldRepository,
    restore,
)

# name: (characters per world, memories per character, worlds)
WORKLOADS = {
    "c10-m10-w1": (10, 10, 1),
    "c100-m10-w1": (100, 10, 1),
    "c10-m100-w1": (10, 100, 1),
    "c10-m10-w10": (10, 10, 10),
}
PHASES = ("load", "save", "command")
WORDS = "gate market guard rumor trade night river promise letter harbor".split()


def build(directory, workload, seed):
    """Fill a new database and return the ID of the world to measure."""
    characters, memories, worlds = WORKLOADS[workload]
    repository = WorldRepository(directory)
    text = random.Random(seed)
    for number in range(worlds):
        definition = WorldDefinition(id=f"w{number}", locations=["hub"], seed=seed)
        with SQLiteVectorStore(":memory:") as store:
            simulation = SimulationOrchestrator(World(definition))
            for index in range(characters):
                key = f"c{index}"
                spec = CharacterDefinition(id=key, name=key)
                simulation.register_character(spec.build(store))
                for item in range(memories):
                    # Fixed IDs and text keep snapshot sizes identical between runs.
                    store.add_memory(
                        f"{definition.id}-{key}-{item}",
                        key,
                        " ".join(text.choices(WORDS, k=12)),
                        1,
                        {},
                        float(item),
                        [],
                        {"memory_type": "episodic"},
                    )
            repository.commit(simulation, store, 0, "created")
    return definition.id


def time_once(directory, world_id, phase):
    """Time one call of one phase, in milliseconds."""
    repository = WorldRepository(directory)
    if phase == "load":
        start = time.perf_counter()
        _, store = restore(repository.load(world_id))
        elapsed = time.perf_counter() - start
    elif phase == "save":
        simulation, store = restore(repository.load(world_id))
        start = time.perf_counter()
        repository.commit(simulation, store, simulation.revision, "saved")
        elapsed = time.perf_counter() - start
    else:
        action = Action(type="TALK", target="c1")
        start = time.perf_counter()
        repository.mutate(world_id, lambda sim, _: sim.submit_action("c0", action), "action")
        return (time.perf_counter() - start) * 1000
    store.close()
    return elapsed * 1000


def summarize(samples):
    ordered = sorted(samples)
    rank = {p: ordered[math.ceil(p * len(ordered) / 100) - 1] for p in (50, 95)}
    return {"samples": len(ordered), "p50_ms": rank[50], "p95_ms": rank[95]}


def measure(workload, samples, cold_samples, seed, work_dir=None):
    with tempfile.TemporaryDirectory(dir=work_dir) as temporary:
        pristine = Path(temporary) / "pristine"
        target = Path(temporary) / "sample"
        world_id = build(pristine, workload, seed)

        def fresh():
            shutil.rmtree(target, ignore_errors=True)
            shutil.copytree(pristine, target)
            return target, world_id

        characters, memories, worlds = WORKLOADS[workload]
        result = {
            "workload": workload,
            "characters_per_world": characters,
            "memories_per_character": memories,
            "worlds": worlds,
            "snapshot_bytes": len(
                WorldRepository(pristine).load(world_id).model_dump_json().encode()
            ),
            "database_bytes": (pristine / "worlds.sqlite3").stat().st_size,
            "warm": {},
            "cold": {},
        }
        context = multiprocessing.get_context("spawn")
        for phase in PHASES:
            time_once(*fresh(), phase)  # warm-up
            result["warm"][phase] = summarize(
                [time_once(*fresh(), phase) for _ in range(samples)]
            )
            if cold_samples:
                # One task per child, so every sample gets a new process.
                with context.Pool(1, maxtasksperchild=1) as pool:
                    result["cold"][phase] = summarize(
                        [pool.apply(time_once, (*fresh(), phase)) for _ in range(cold_samples)]
                    )
        return result


def environment():
    return {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "cpu_count": os.cpu_count(),
        "sqlite": sqlite3.sqlite_version,
        "pydantic": pydantic.__version__,
        "cognicore": cognicore.__version__,
    }


def bounded(low, high):
    def parse(value):
        number = int(value)
        if not low <= number <= high:
            raise argparse.ArgumentTypeError(f"must be between {low} and {high}")
        return number

    return parse


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="python -m benchmarks.persistence",
        description="Measure world snapshot save, load and command latency.",
    )
    parser.add_argument("--workloads", nargs="+", choices=WORKLOADS, default=list(WORKLOADS))
    parser.add_argument("--samples", type=bounded(1, 1000), default=30, help="warm samples")
    parser.add_argument(
        "--cold-samples", type=bounded(0, 100), default=5, help="new-process samples, 0 to skip"
    )
    parser.add_argument("--seed", type=bounded(0, 2**63 - 1), default=0)
    parser.add_argument(
        "--work-dir", type=Path, help="parent of the temporary database; selects the disk measured"
    )
    parser.add_argument("--output", type=Path, help="write the JSON report here, not to stdout")
    args = parser.parse_args(argv)
    for directory in (args.work_dir, args.output and args.output.parent):
        if directory and not directory.is_dir():
            parser.error(f"not a directory: {directory}")

    report = {
        "benchmark": "persistence",
        "benchmark_version": 1,
        "seed": args.seed,
        "environment": environment(),
        "results": [
            measure(name, args.samples, args.cold_samples, args.seed, args.work_dir)
            for name in args.workloads
        ],
    }
    text = json.dumps(report, indent=2) + "\n"
    if args.output is None:
        print(text, end="")
        return
    # Replace the file only after the whole report is written.
    with tempfile.TemporaryDirectory(dir=args.output.parent) as temporary:
        partial = Path(temporary) / args.output.name
        partial.write_text(text, encoding="utf-8")
        os.replace(partial, args.output)


if __name__ == "__main__":
    main()
