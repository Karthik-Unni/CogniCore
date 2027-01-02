# Contributor-program verification

Baseline on `ded001c`: 58 Python tests passed with 87% coverage and one upstream Starlette/httpx deprecation warning. The existing backend CI runs on Linux and Windows succeeded on the merged foundation/main history.

Fresh dependency audits: auditable installed Python dependencies have no known findings; the local unpublished `cognicore-sdk` package was skipped because it is not on PyPI. Frontend runtime-only audit has zero findings. The full legacy frontend development audit has **13 findings: 2 critical, 6 high, 5 moderate**. These remain a release blocker and are scoped in SEC-01; no unsafe forced upgrade or public deployment was performed.

Legacy frontend build and lint passed. These do not validate its inline script or browser security. The proposed 11-package graphics set resolved with strict peer checking in an ignored directory; no real renderer/game was implemented or verified.

Final local checks: **78 tests passed** (58 existing plus 20 contributor-tool cases), one upstream warning. Full SDK/backend tests include WebSocket recovery and process restart. Both existing and tooling-specific Ruff lint/format checks passed. All 80 issue specifications, documentation links, acyclic dependencies, exact metadata and first-wave declared write isolation passed validation. The plan command performed no GitHub mutations.

Tool regressions cover duplicate/closed issue detection, wrong labels, cycles, missing references, write conflicts, required sections, atomic checkpoints, pagination, bounded read retries, no ambiguous write retry, partial-publication recovery, explicit publication flags and PR-label checks. Deterministic index/graph/conflict rendering passed.

README and SDK quick-start Python examples executed successfully with disposable storage. Wheel and sdist built successfully in an isolated build environment. This build does not replace the future installed-artifact/core-only smoke task. `git diff --check` passed. Runtime implementation and existing tests were preserved.

Authenticated baseline CI evidence: [Backend foundation run](https://github.com/Karthik-Unni/CogniCore/actions/runs/53280950311), with `verify (ubuntu-latest)` and `verify (windows-latest)` both successful. No rulesets were configured; classic main protection returned 404. Private vulnerability reporting was disabled. No repository settings were changed.

Machine-readable sanitized evidence is in [evidence.json](evidence.json). Remote publication and new branch CI results are recorded in the [delivery report](DELIVERY.md) once completed. No credentials, local databases, virtual environments, caches or environment files belong in this PR. The pre-existing untracked `.env.example` is intentionally preserved and excluded.
