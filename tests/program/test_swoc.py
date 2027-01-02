"""Regression coverage for safe, resumable contributor administration."""

import copy
import subprocess
import sys

import pytest
import requests

from tools.swoc.__main__ import check_pr
from tools.swoc.github import BASE, GitHub, find_issue, milestone_description, publish
from tools.swoc.manifest import ROOT, load, marker, render, save, validate


@pytest.fixture
def manifest():
    return copy.deepcopy(load())


def test_complete_manifest_and_document_links(manifest):
    result = validate(manifest)
    assert result["candidates"] == 80
    assert result["wave_one"] == 26


@pytest.mark.parametrize(
    "change, expected",
    [
        ("duplicate", "duplicate issue ID"),
        ("cycle", "dependency cycle"),
        ("labels", "invalid mandatory labels"),
        ("reference", "invalid existing reference"),
        ("conflict", "first-wave write conflict"),
        ("section", "required sections"),
        ("planned", "planned reference has no prerequisite owner"),
    ],
)
def test_quality_gate_rejects_invalid_backlog(manifest, change, expected):
    first, second = manifest["issues"][:2]
    if change == "duplicate":
        manifest["issues"].append(copy.deepcopy(first))
    elif change == "cycle":
        first["dependencies"] = [second["id"]]
        second["dependencies"] = [first["id"]]
    elif change == "labels":
        first["labels"].append("Hard")
    elif change == "reference":
        first["references"].append("cognicore/does-not-exist.py")
    elif change == "conflict":
        second["affected_files"].append(first["affected_files"][0])
    elif change == "section":
        first["body"] = first["body"].replace("# Testing Requirements", "# Tests")
    else:
        first["prerequisite_files"].append("future/unowned.py")
    with pytest.raises(ValueError, match=expected):
        validate(manifest)


def test_manifest_checkpoint_and_reports_are_repeatable(manifest, tmp_path):
    destination = tmp_path / "docs/swoc"
    destination.mkdir(parents=True)
    save(manifest, destination / "issues.json")
    assert load(destination / "issues.json") == manifest
    assert not (destination / "issues.tmp").exists()
    render(manifest, tmp_path)
    first = {p.name: p.read_bytes() for p in destination.iterdir()}
    render(manifest, tmp_path)
    assert {p.name: p.read_bytes() for p in destination.iterdir()} == first


def test_closed_issues_are_not_duplicated(manifest):
    item = manifest["issues"][0]
    row = {"title": item["title"], "body": marker(item), "state": "closed", "number": 42}
    assert find_issue(item, [row]) is row
    with pytest.raises(ValueError, match="duplicate remote"):
        find_issue(item, [row, dict(row, number=43)])
    with pytest.raises(ValueError, match="unowned remote title"):
        find_issue(item, [dict(row, body="independent issue")])


class Response:
    def __init__(self, status, payload=None, headers=None):
        self.status_code = status
        self.payload = payload
        self.headers = headers or {}

    def json(self):
        return self.payload


class Session:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.calls = []

    def request(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        response = next(self.responses)
        if isinstance(response, Exception):
            raise response
        return response


def test_github_pagination_and_fixed_host():
    session = Session(
        [Response(200, [{"number": n} for n in range(100)]), Response(200, [{"number": 100}])]
    )
    api = GitHub(session=session, sleep=lambda _: None)
    assert len(api.pages(BASE + "/issues?state=all")) == 101
    assert "page=2" in session.calls[1][0][1]
    assert session.calls[0][1]["allow_redirects"] is False
    with pytest.raises(ValueError, match="outside"):
        api.request("GET", "/repos/another/project/issues")


def test_reads_retry_but_ambiguous_writes_do_not():
    sleeps = []
    session = Session([Response(429, headers={"Retry-After": "90"}), Response(200, [])])
    assert GitHub(session=session, sleep=sleeps.append).pages(BASE + "/labels") == []
    assert sleeps == [30]
    session = Session([requests.Timeout("synthetic sensitive detail")])
    with pytest.raises(RuntimeError, match="verify remote state") as caught:
        GitHub(session=session).request("POST", BASE + "/issues", {"title": "test"})
    assert len(session.calls) == 1
    assert "sensitive detail" not in str(caught.value)


class FakeAPI:
    """Models persistent remote state across a partially failed publication."""

    def __init__(self, data):
        self.data = data
        self.rows = []
        self.fail_on_second = True
        self.milestones = {}
        self.creates = 0
        self.sleep = lambda _: None

    def pages(self, path):
        if "/issues?" in path:
            return list(self.rows)
        if "/labels" in path:
            return [{"name": name} for name in self.data["labels"]]
        return list(self.milestones.values())

    def request(self, method, path, payload=None):
        if path == BASE:
            return {"full_name": "Karthik-Unni/CogniCore", "has_issues": True}
        if method == "POST" and path.endswith("/milestones"):
            number = len(self.milestones) + 1
            row = dict(payload, number=number)
            self.milestones[number] = row
            return row
        if method == "PATCH":
            number = int(path.rsplit("/", 1)[1])
            self.milestones[number].update(payload)
            return self.milestones[number]
        if method == "POST":
            if self.fail_on_second and len(self.rows) == 1:
                self.fail_on_second = False
                raise RuntimeError("synthetic partial failure")
            self.creates += 1
            number = len(self.rows) + 10
            row = dict(
                payload,
                number=number,
                html_url=f"https://github.com/example/{number}",
                state="open",
                assignees=[],
            )
            row["labels"] = [{"name": n} for n in payload["labels"]]
            row["milestone"] = {"number": payload["milestone"]}
            self.rows.append(row)
            return row
        return next(r for r in self.rows if r["number"] == int(path.rsplit("/", 1)[1]))


def test_partial_publication_resumes_without_duplicate_issues(manifest, monkeypatch):
    manifest["issues"] = manifest["issues"][:2]
    # This fake remote starts empty even when the checked-in manifest is published.
    for item in manifest["issues"]:
        item.update(github_number=None, github_url=None, github_state=None)
    api = FakeAPI(manifest)
    checkpoints = []
    monkeypatch.setattr("tools.swoc.github.render", lambda _: None)
    with pytest.raises(RuntimeError, match="partial failure"):
        publish(manifest, api, checkpoint=lambda d: checkpoints.append(copy.deepcopy(d)))
    assert checkpoints[-1]["issues"][0]["github_number"] == 10
    assert checkpoints[-1]["issues"][1]["github_number"] is None
    result = publish(manifest, api, checkpoint=lambda _: None)
    assert result["verified_open_unassigned_issues"] == 2
    assert api.creates == 2
    publish(manifest, api, checkpoint=lambda _: None)
    assert api.creates == 2


@pytest.mark.parametrize(
    "labels, requested, valid",
    [
        ([], False, True),
        ([], True, False),
        (["SWoC27", "Easy"], True, True),
        (["SWoC27", "Easy", "Hard"], True, False),
        (["swoc27", "easy"], True, False),
    ],
)
def test_exact_pr_labels(labels, requested, valid):
    event = {
        "pull_request": {
            "labels": [{"name": n} for n in labels],
            "body": "- [x] SWoC27 participation requested" if requested else "",
        }
    }
    if valid:
        assert check_pr(event)
    else:
        with pytest.raises(ValueError, match="exactly one"):
            check_pr(event)


def test_publish_requires_explicit_flags():
    result = subprocess.run(
        [sys.executable, "-m", "tools.swoc", "publish"], cwd=ROOT, capture_output=True, text=True
    )
    assert result.returncode == 2
    assert "requires --apply" in result.stderr


def test_milestone_links_distinguish_planned_from_published(manifest):
    item = manifest["issues"][0]
    item["github_number"] = 123
    description = milestone_description(manifest, item["milestone"])
    assert f"#123 ({item['id']})" in description
    assert "(planned)" in description
