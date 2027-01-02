"""Narrow GitHub operations with no credential logging or arbitrary host support."""

import os
import subprocess
import time

import requests

from .manifest import REPO, marker, render, save

BASE = f"/repos/{REPO}"


class GitHub:
    def __init__(self, session=None, sleep=time.sleep):
        self.sleep = sleep
        self.session = session or requests.Session()
        if session is not None:
            return
        token = os.environ.get("GH_TOKEN")
        if not token:
            result = subprocess.run(
                ["git", "credential", "fill"],
                input="protocol=https\nhost=github.com\n\n",
                capture_output=True,
                text=True,
                timeout=20,
                env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "Never"},
            )
            values = dict(line.split("=", 1) for line in result.stdout.splitlines() if "=" in line)
            token = values.get("password") if result.returncode == 0 else None
        if not token:
            raise RuntimeError("GitHub authentication unavailable; nothing published")
        self.session.headers.update(
            {
                "Authorization": "Bearer " + token,
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "CogniCore-maintainer-tooling",
            }
        )

    def request(self, method, path, payload=None):
        if not path.startswith(BASE + "/") and path != BASE:
            raise ValueError("operation outside the approved repository")
        for attempt in range(3):
            try:
                response = self.session.request(
                    method,
                    "https://api.github.com" + path,
                    json=payload,
                    timeout=30,
                    allow_redirects=False,
                )
            except requests.RequestException:
                if method == "GET" and attempt < 2:
                    self.sleep(2**attempt)
                    continue
                raise RuntimeError(
                    "GitHub transport failure; verify remote state before rerunning"
                ) from None
            if response.status_code in (200, 201, 204):
                return response.json() if response.status_code != 204 else None
            if method == "GET" and response.status_code in (429, 502, 503) and attempt < 2:
                delay = response.headers.get("Retry-After", "2")
                self.sleep(min(30, max(1, int(delay))) if delay.isdigit() else 2)
                continue
            raise RuntimeError(
                f"GitHub {method} failed with HTTP {response.status_code}; "
                "no automatic write retry; inspect rate limits/remote state"
            )
        raise RuntimeError("GitHub read retry limit reached")

    def pages(self, path):
        result = []
        for page in range(1, 101):
            rows = self.request(
                "GET", path + ("&" if "?" in path else "?") + f"per_page=100&page={page}"
            )
            if not isinstance(rows, list):
                raise RuntimeError("unexpected paginated response")
            result.extend(rows)
            if len(rows) < 100:
                return result
        raise RuntimeError("pagination limit reached; refusing incomplete inventory")


def find_issue(item, existing):
    matches = [row for row in existing if marker(item) in (row.get("body") or "")]
    if len(matches) > 1:
        raise ValueError(f"duplicate remote stable marker for {item['id']}")
    collisions = [
        row
        for row in existing
        if row["title"].casefold() == item["title"].casefold() and row not in matches
    ]
    if collisions:
        raise ValueError(f"unowned remote title collision for {item['id']}; review manually")
    return matches[0] if matches else None


def milestone_description(data, key):
    milestone = data["milestones"][key]
    related = []
    for item in data["issues"]:
        if item["milestone"] == key:
            related.append(
                f"#{item['github_number']} ({item['id']})"
                if item["github_number"]
                else item["id"] + " (planned)"
            )
    return (
        f"<!-- cognicore-swoc27:{key} -->\nObjective: {milestone['objective']}\n\n"
        f"Deliverables: {milestone['deliverables']}\n\nDependencies: {milestone['dependencies']}\n\n"
        f"Completion criteria: {milestone['completion']}\n\nRelevant issues: " + ", ".join(related)
    )


def publish(data, api, checkpoint=save):
    repository = api.request("GET", BASE)
    if (
        repository["full_name"] != REPO
        or repository.get("archived")
        or not repository.get("has_issues")
    ):
        raise ValueError("repository is not the expected writable issue target")
    existing = [r for r in api.pages(BASE + "/issues?state=all") if "pull_request" not in r]
    wave = [i for i in data["issues"] if i["wave"] == 1]
    # Check every collision before the first mutation.
    for item in wave:
        find_issue(item, existing)
    labels = {r["name"].casefold(): r for r in api.pages(BASE + "/labels")}
    for name, metadata in data["labels"].items():
        previous = labels.get(name.casefold())
        if previous and previous["name"] != name:
            raise ValueError(f"label capitalization collision: {name}; maintainer review required")
        if not previous:
            api.request("POST", BASE + "/labels", {"name": name, **metadata})
            api.sleep(1)
    milestones = {r["title"]: r for r in api.pages(BASE + "/milestones?state=all")}
    for key, milestone in data["milestones"].items():
        previous = milestones.get(milestone["title"])
        if previous and f"<!-- cognicore-swoc27:{key} -->" not in (
            previous.get("description") or ""
        ):
            raise ValueError(f"unowned milestone collision: {key}")
        if not previous:
            previous = api.request(
                "POST",
                BASE + "/milestones",
                {"title": milestone["title"], "description": milestone_description(data, key)},
            )
            api.sleep(1)
        milestone["github_number"] = previous["number"]
        checkpoint(data)
    for item in wave:
        row = find_issue(item, existing)
        if row is None:
            row = api.request(
                "POST",
                BASE + "/issues",
                {
                    "title": item["title"],
                    "body": item["body"],
                    "labels": item["labels"],
                    "milestone": data["milestones"][item["milestone"]]["github_number"],
                },
            )
            existing.append(row)
            api.sleep(1.2)
        item.update(
            github_number=row["number"], github_url=row["html_url"], github_state=row["state"]
        )
        checkpoint(data)
        print(f"Verified identity {item['id']}: {row['html_url']}", flush=True)
    for key, milestone in data["milestones"].items():
        api.request(
            "PATCH",
            BASE + f"/milestones/{milestone['github_number']}",
            {"description": milestone_description(data, key)},
        )
        api.sleep(1)
    render(data)
    return verify(data, api)


def verify(data, api):
    labels = {r["name"] for r in api.pages(BASE + "/labels")}
    missing = set(data["labels"]) - labels
    if missing:
        raise ValueError(f"missing exact labels: {sorted(missing)}")
    milestones = {r["number"]: r for r in api.pages(BASE + "/milestones?state=all")}
    count = 0
    for item in data["issues"]:
        if item["github_number"] is None:
            continue
        row = api.request("GET", BASE + f"/issues/{item['github_number']}")
        expected_milestone = data["milestones"][item["milestone"]]["github_number"]
        if (
            row["title"] != item["title"]
            or row["body"] != item["body"]
            or {r["name"] for r in row["labels"]} != set(item["labels"])
            or not row.get("milestone")
            or row["milestone"]["number"] != expected_milestone
            or row.get("assignees")
            or row["state"] != "open"
        ):
            raise ValueError(f"remote metadata/body drift: {item['id']}")
        count += 1
    for key, milestone in data["milestones"].items():
        row = milestones.get(milestone["github_number"])
        if (
            not row
            or row["title"] != milestone["title"]
            or row["description"] != milestone_description(data, key)
        ):
            raise ValueError(f"remote milestone drift: {key}")
    return {
        "exact_labels": len(data["labels"]),
        "milestones": len(data["milestones"]),
        "verified_open_unassigned_issues": count,
    }
