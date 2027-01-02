# Contributing to CogniCore

Thank you for helping build a reusable intelligence engine. Read the [architecture](docs/ARCHITECTURE.md), [Code of Conduct](CODE_OF_CONDUCT.md) and [roadmap](ROADMAP.md) before choosing work.

## Choose a coherent task

Check open and recently closed issues and existing PRs. Select an unassigned issue labeled `ready`, describe your intended approach, affected components and proposed tests, and wait for maintainer assignment. Do not start duplicate work on an assigned issue. Dependency-blocked work is not assignable. Normally take one issue at a time; discuss scope changes before implementing them.

Use your fork and a branch such as `fix/SDK-01-character-validation`. Never push directly to main. Keep one independently reviewable responsibility per PR, including its tests and necessary documentation. Do not split work merely to inflate contribution counts. The soft effort/size guidance in the [SWoC policy](docs/swoc/PARTICIPATION.md) is not a correctness limit.

## Set up and verify

Follow [Windows](docs/development/WINDOWS.md) or [Linux](docs/development/LINUX.md), then [testing instructions](docs/development/TESTING.md). Reproduce the issue on current main. Keep the existing offline path usable. Do not introduce paid model calls in tests; use deterministic fakes and explicit fixtures.

Preserve public contracts unless the assigned issue explicitly includes a compatible migration. Python owns intelligence and consequential actions. Frontend components consume authorized projections; do not port emotion, memory or secret rules into JavaScript. Read relevant project skills when working on 3D features, checking examples against the actual dependency versions.

## Submit a PR

Link the assigned issue, explain the before/after behavior and why the implementation fits the architecture, and include commands/results for meaningful tests. Use the [PR template](.github/PULL_REQUEST_TEMPLATE.md). Include browser evidence for UI changes without exposing credentials or private character knowledge. Call out API/snapshot changes, dependency licenses, failure paths and any limitations. Fix failures and respond to review comments before requesting another review.

Conventional commit messages are encouraged, for example `fix(memory): preserve filtering before retrieval limits`. Avoid unrelated formatting, generated asset churn or dependency upgrades. Commit reproducible lock updates with dependency changes and explain the reason. Never commit environment files, tokens, local databases, virtual environments, caches or unlicensed assets.

AI-assisted development is welcome when you can explain and maintain every submitted change. Check generated code, citations and licenses; provide tests and disclose material assistance in the PR when useful for review. Never send private reports, secrets or private simulation data to external tools without permission.

## Review and attribution

Karthik Unnikrishnan retains final architecture, assignment, review and merge authority. Passing CI is necessary but not sufficient for approval. Maintainers verify SWoC labels on eligible PRs; contributors do not determine their own final difficulty. Do not open placeholder PRs or unrelated documentation issues for program credit. Basic housekeeping is maintained directly by the project.

See [maintainer workflow](docs/maintainers/WORKFLOW.md) for transparent progress/reassignment guidance. Raise disagreements respectfully with a concrete alternative and evidence. For sensitive conduct concerns use the private contact in the Code of Conduct. For vulnerabilities use [SECURITY.md](SECURITY.md), never a public issue.

By contributing, you confirm you have the right to submit your work under the repository's MIT license and will preserve applicable third-party notices. This does not change the licenses of third-party dependencies or assets.
