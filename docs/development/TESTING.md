# Testing and review evidence

Activate the Python 3.13 environment or use its explicit interpreter. The full offline suite includes core behavior, API validation/authorization, WebSocket recovery, isolation, concurrent writes, and abrupt-process restart.

```bash
python -m pytest -q
python -m pytest --cov=cognicore --cov-report=term-missing
python -m ruff check cognicore tests examples
python -m ruff format --check cognicore tests examples
python -m build
python -m pip_audit --progress-spinner off
python -m tools.swoc validate
python -m pytest -q tests/program
python -m ruff check --config tools/swoc/ruff.toml tools/swoc tests/program
python -m ruff format --check --config tools/swoc/ruff.toml tools/swoc tests/program
```

The contributor tooling is checked separately so the original SDK lint configuration and behavior stay unchanged. `tools.swoc validate` checks manifest quality, references, dependency cycles, wave availability, metadata and local documentation links; it does not publish anything.

Use focused tests while developing, then run the full affected suite. Add regression cases for the bug, boundaries, invalid input and failure recovery; do not merely copy implementation logic into assertions. All intelligence tests must work without API keys. Provider adapters use deterministic mocks; a paid live test requires explicit maintainer approval.

Run the legacy frontend checks from `demo/frontend`: `npm ci`, `npm run build`, `npm run lint`, and `npm audit`. Record development versus runtime findings separately (`npm audit --omit=dev`). A build is not a browser playtest. Future UI/game issues require browser interaction evidence, loading/error/reconnect states, keyboard accessibility and relevant rendering/resource measurements.

For snapshots/API changes, run `python examples/export_contracts.py` and review generated differences alongside compatibility fixtures. Never silently update an expectation to hide a regression. Benchmarks must document workload, environment and variance; do not claim production performance from a tiny sample.

Known baseline: 58 Python tests pass, with one upstream Starlette/httpx deprecation warning. Coverage is 87% overall and 96% for the API module; it is not proof of complete correctness. The social graph export and paid adapters have substantial untested branches. The existing ESLint configuration targets JS/JSX files, not the prototype's inline script.

PR evidence should include exact commands and relevant results, not full private logs or credentials. Security findings belong in [private reporting](../../SECURITY.md).
