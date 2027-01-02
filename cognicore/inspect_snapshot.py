"""Read-only inspection of one exported snapshot file.

    python -m cognicore.inspect_snapshot world.json
    python -m cognicore.inspect_snapshot world.json --private-debug

The default output is the public world view. ``--private-debug`` prints the whole validated
snapshot, including every memory and secret, and warns on stderr.
"""

import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError

from cognicore.state import Snapshot, restore


def _reason(error):
    """Explain a validation failure without repeating anything stored in the file."""
    problems = []
    for item in error.errors(include_url=False, include_context=False, include_input=False):
        where = ".".join(str(part) for part in item["loc"])
        # Messages for nested values can quote them, so only whole-file messages are shown.
        problems.append(f"{where}: {item['type']}" if where else item["msg"])
    return "; ".join(problems[:10])


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="python -m cognicore.inspect_snapshot",
        description="Validate one snapshot JSON file and print it. The file is never modified.",
    )
    parser.add_argument("path", type=Path, help="snapshot JSON file")
    parser.add_argument(
        "--private-debug",
        action="store_true",
        help="print the whole snapshot, including private memories and secrets",
    )
    args = parser.parse_args(argv)

    try:
        snapshot = Snapshot.model_validate_json(args.path.read_bytes())
        # restore() works on an in-memory store, so no database is opened or created.
        simulation, store = restore(snapshot)
        with store:
            view = simulation.public_view()
    except OSError as error:
        parser.error(f"cannot read {args.path}: {error.strerror}")
    except ValidationError as error:
        parser.error(f"invalid snapshot: {_reason(error)}")
    except Exception as error:
        # A traceback or exception message could include private values.
        parser.error(f"invalid snapshot: {type(error).__name__}")

    if args.private_debug:
        print(
            "warning: --private-debug prints private character memories and secrets",
            file=sys.stderr,
        )
        view = snapshot
    # json.dumps escapes non-ASCII text, so any console encoding can print it.
    print(json.dumps(view.model_dump(mode="json"), indent=2))


if __name__ == "__main__":
    main()
