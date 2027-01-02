"""Manifest quality checks and deterministic maintainer reports."""

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "docs/swoc/issues.json"
REPO = "Karthik-Unni/CogniCore"
SECTIONS = (
    "Overview",
    "Current Implementation",
    "Expected Behavior",
    "Technical Requirements",
    "Suggested Implementation Approach",
    "Relevant Files and Components",
    "Example Use Case",
    "Acceptance Criteria",
    "Testing Requirements",
    "Dependencies",
    "Out of Scope",
    "Difficulty and Metadata",
    "Contribution Instructions",
)
DIFFICULTIES = {"Easy", "Medium", "Hard"}


def load(path=MANIFEST):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save(data, path=MANIFEST):
    path = Path(path)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def marker(item):
    return f"<!-- cognicore-swoc27:{item['id']} -->"


def ancestors(key, by_id, visiting=None):
    visiting = set() if visiting is None else visiting
    if key in visiting:
        raise ValueError(f"dependency cycle at {key}")
    if key not in by_id:
        raise ValueError(f"unknown dependency {key}")
    result = set()
    for dependency in by_id[key]["dependencies"]:
        result.add(dependency)
        result.update(ancestors(dependency, by_id, visiting | {key}))
    return result


def safe_path(value):
    path = Path(value)
    return not path.is_absolute() and ".." not in path.parts and "\\" not in value


def validate(data, root=ROOT, check_docs=True):
    errors = []
    if data.get("repository") != REPO or data.get("schema_version") != 1:
        errors.append("unexpected repository or manifest version")
    items = data.get("issues", [])
    by_id = {item["id"]: item for item in items}
    if len(by_id) != len(items):
        errors.append("duplicate issue ID")
    if len({item["title"].casefold() for item in items}) != len(items):
        errors.append("duplicate title")
    ready_writes = {}
    for item in items:
        key = item["id"]
        try:
            prerequisites = ancestors(key, by_id)
        except ValueError as exc:
            errors.append(str(exc))
            prerequisites = set()
        labels = item["labels"]
        if "SWoC27" not in labels or set(labels) & DIFFICULTIES != {item["difficulty"]}:
            errors.append(f"{key}: invalid mandatory labels")
        if len(labels) != len(set(labels)) or any(x not in data["labels"] for x in labels):
            errors.append(f"{key}: duplicate or unknown labels")
        if item["component"] not in labels or item["priority"] not in labels:
            errors.append(f"{key}: component/priority mismatch")
        if item["milestone"] not in data["milestones"]:
            errors.append(f"{key}: unknown milestone")
        expected_status = "blocked" if item["dependencies"] else "ready"
        if item["status"] != expected_status or expected_status not in labels:
            errors.append(f"{key}: initial status mismatch")
        if item["wave"] == 1 and item["dependencies"]:
            errors.append(f"{key}: first-wave dependency")
        body = item["body"]
        if marker(item) not in body or re.findall(r"^# (.+)$", body, re.M) != list(SECTIONS):
            errors.append(f"{key}: missing marker or required sections")
        if len(item["acceptance_criteria"]) < 3 or len(item["testing_requirements"]) < 2:
            errors.append(f"{key}: insufficient acceptance/test criteria")
        for criterion in item["acceptance_criteria"]:
            if f"- [ ] {criterion}" not in body:
                errors.append(f"{key}: criterion/body drift")
        planned = {p for dependency in prerequisites for p in by_id[dependency]["new_files"]}
        for path in item["references"]:
            if not safe_path(path) or not (root / path).is_file():
                errors.append(f"{key}: invalid existing reference {path}")
        for path in item["prerequisite_files"]:
            if path not in planned:
                errors.append(f"{key}: planned reference has no prerequisite owner: {path}")
        for path in item["affected_files"] + item["new_files"]:
            if not safe_path(path):
                errors.append(f"{key}: unsafe path {path}")
        if item["wave"] == 1:
            for path in item["affected_files"]:
                if path in ready_writes:
                    errors.append(
                        f"first-wave write conflict: {ready_writes[path]} / {key}: {path}"
                    )
                ready_writes[path] = key
        number = item["github_number"]
        if number is not None and (not isinstance(number, int) or number <= 0):
            errors.append(f"{key}: invalid GitHub number")
    if check_docs:
        for relative in data["documentation"]:
            file = root / relative
            if not file.is_file():
                errors.append(f"missing documentation {relative}")
                continue
            for target in re.findall(r"\]\(([^)]+)\)", file.read_text(encoding="utf-8")):
                if ":" in target or target.startswith("#"):
                    continue
                target = target.split("#")[0]
                if target and not (file.parent / target).exists():
                    errors.append(f"{relative}: broken local link {target}")
    if errors:
        raise ValueError("\n".join(errors))
    return {
        "candidates": len(items),
        "wave_one": sum(i["wave"] == 1 for i in items),
        "distribution": dict(Counter(i["difficulty"] for i in items)),
    }


def render(data, root=ROOT):
    directory = root / "docs/swoc"
    lines = [
        "# SWoC 2027 engineering backlog",
        "",
        "This is a reviewed planning backlog, not a claim that its features exist. "
        "Wave 1 contains 26 independent tasks; 54 dependent candidates remain local and blocked. "
        "Wait for maintainer assignment. The infrastructure PR must be reviewed before assignment.",
        "",
        "See [assessment](ASSESSMENT.md), [participation](PARTICIPATION.md), "
        "[full specifications](issues.json), [dependencies](DEPENDENCIES.md), "
        "[write conflicts](CONFLICTS.md), [verification](VERIFICATION.md) and "
        "[maintainer workflow](../maintainers/WORKFLOW.md).",
        "",
        "| ID | Task / GitHub issue | Difficulty | Wave | Dependencies | Status |",
        "|---|---|---|---:|---|---|",
    ]
    graph = [
        "# Dependency graph",
        "",
        "Arrows point from prerequisite to dependent. "
        "Wave is topological depth, not automatic availability. Verify merged PRs before promotion.",
        "",
        "```mermaid",
        "flowchart TD",
    ]
    owners = defaultdict(list)
    for item in data["issues"]:
        title = item["title"]
        if item.get("github_url"):
            title = f"[{title}]({item['github_url']})"
        lines.append(
            f"| {item['id']} | {title} | {item['difficulty']} | {item['wave']} | "
            f"{', '.join(item['dependencies']) or 'None'} | {item['status']} |"
        )
        graph.append(f'  {item["id"].replace("-", "_")}["{item["id"]}"]')
        for dependency in item["dependencies"]:
            graph.append(f"  {dependency.replace('-', '_')} --> {item['id'].replace('-', '_')}")
        for path in item["affected_files"]:
            owners[path].append(item["id"])
    graph.extend(["```", ""])
    conflicts = [
        "# Shared-file coordination",
        "",
        "The initial 26 tasks have no overlapping declared write files. References are read "
        "context, not write ownership. Contributors must discuss additional shared edits "
        "before widening scope. Generated lockfiles, shared exports and new common test "
        "fixtures can still create incidental conflicts.",
        "",
        "Later tasks below require a merge order even when their prerequisite issues are "
        "complete. Prefer one active owner of each core file and rebase after the first merge.",
        "",
        "| Shared path | Candidate owners |",
        "|---|---|",
    ]
    for path, keys in sorted(owners.items()):
        if len(keys) > 1:
            conflicts.append(f"| `{path}` | {', '.join(keys)} |")
    for filename, content in [
        ("README.md", lines),
        ("DEPENDENCIES.md", graph),
        ("CONFLICTS.md", conflicts),
    ]:
        (directory / filename).write_text("\n".join(content).rstrip() + "\n", encoding="utf-8")
