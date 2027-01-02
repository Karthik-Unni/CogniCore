"""All commands are read-only unless publish receives both explicit flags."""

import argparse
import json
import subprocess
import sys

from .manifest import DIFFICULTIES, REPO, load, render, validate


def check_pr(event):
    pr = event["pull_request"]
    labels = {label["name"] for label in pr.get("labels", [])}
    requested = "- [x] swoc27 participation requested" in (pr.get("body") or "").lower()
    if requested or "SWoC27" in labels:
        if "SWoC27" not in labels or len(labels & DIFFICULTIES) != 1:
            raise ValueError(
                "eligible program PRs require SWoC27 and exactly one of Easy, Medium, Hard"
            )
    return (
        "Program metadata valid (or participation not requested); maintainer review still required"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command", choices=["validate", "plan", "render", "publish", "verify", "check-pr"]
    )
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--repo")
    parser.add_argument("--wave", type=int)
    parser.add_argument("--event")
    args = parser.parse_args()
    if args.command == "check-pr":
        if not args.event:
            parser.error("check-pr requires --event")
        with open(args.event, encoding="utf-8") as file:
            print(check_pr(json.load(file)))
        return
    data = load()
    result = validate(data)
    if args.command == "render":
        render(data)
    elif args.command == "plan":
        result["would_publish"] = [i["id"] for i in data["issues"] if i["wave"] == 1]
        result["mutations"] = False
    elif args.command in ("publish", "verify"):
        from .github import GitHub, publish, verify

        if args.command == "publish":
            if not args.apply or args.repo != REPO or args.wave != 1:
                parser.error("publish requires --apply --repo Karthik-Unni/CogniCore --wave 1")
            branch = subprocess.check_output(["git", "branch", "--show-current"], text=True).strip()
            if branch != "feat/swoc27-contributor-program":
                parser.error("publication requires the reviewed contributor-program branch")
            result = publish(data, GitHub())
        else:
            result = verify(data, GitHub())
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
