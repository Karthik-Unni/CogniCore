# Changelog

This file distinguishes repository development from published packages. No 0.2.0 release or deployment is announced by these changes.

## Unreleased — contributor program

- SWoC27 contributor, conduct, security, assignment and review policies.
- Current maturity assessment, product architecture, milestone/issue manifest and staged contributor waves.
- Issue/PR templates and least-privilege maintainer validation tooling.

## Unreleased — SDK 0.2.0 / CogniCore 2.0 foundation

Merged in [PR #1](https://github.com/Karthik-Unni/CogniCore/pull/1), with subsequent main/feature synchronization in PR #2.

- Configurable scenario/action/event/goal contracts and offline simulation.
- Complete validated snapshots and atomic SQLite world persistence with revision conflict checks.
- Authenticated FastAPI commands and replay/resync WebSockets; three-NPC API integration example.
- Fixes for empty goals, duplicate decay, secret redisclosure, memory consolidation/restoration and invalid actions.
- Regression, API and real-process restart tests; backend CI, dependency lock and MIT license.

See [migration notes](docs/MIGRATION_0_2.md) for intentional behavior changes. Earlier git history includes the 0.1.x SDK and standalone Ravenwood Inn prototype; that prototype is not the new backend-driven showcase.
