# SWoC contributor-program delivery

The repository assessment, architecture, contributor policies, full issue specifications and administration tooling are prepared on `feat/swoc27-contributor-program`. The baseline implementation remains unchanged. Authenticated GitHub verification confirmed all published issue bodies, exact labels, milestones, open status and absence of assignees. No engineering implementation, repository settings, deployment or release was changed.

The complete [backlog index](README.md) contains every issue URL once published. There are 80 candidate specifications: 9 Easy, 39 Medium, 32 Hard. The first wave contains 26 independent tasks: 7 Easy, 15 Medium, 4 Hard. The remaining 54 stay local and blocked; later-wave estimates and acceptance criteria must be refreshed when prerequisite contracts merge.

Immediate maintainer decisions: review the infrastructure PR before assigning work; consider enabling private vulnerability reporting; approve a main ruleset that preserves owner access; prioritize dependency remediation and foundational validation. These settings are proposed, not enabled. Review policies require one active issue per contributor, an approach before assignment, focused PRs, exact program labels and final maintainer judgment.

Production blockers remain: legacy frontend security/integration, static authentication lifecycle and budgets, unbounded memory growth within a bounded snapshot, full-snapshot polling costs, absent client/showcase integration, incomplete provider/installed-artifact verification, and unproven operational deployment/release procedures. See [assessment](ASSESSMENT.md), [architecture](../ARCHITECTURE.md), [roadmap](../../ROADMAP.md), [dependencies](DEPENDENCIES.md), [conflicts](CONFLICTS.md), [verification](VERIFICATION.md), [workflow](../maintainers/WORKFLOW.md) and [review](../maintainers/REVIEW.md).

## Branch and review

- [Contributor branch](https://github.com/Karthik-Unni/CogniCore/tree/feat/swoc27-contributor-program)
- [Draft PR #29](https://github.com/Karthik-Unni/CogniCore/pull/29), targeting main; not merged.
- `eddfa18`: `docs: establish SWoC27 contributor program and engineering backlog`
- `b0cb99a`: `feat(tooling): add validated resumable SWoC issue administration`
- A final publication-record commit contains the verified remote IDs, dependency links and this report; consult the branch log for its hash.

## Labels and milestones

29 requested labels verified exactly: `SWoC27`, `Easy`, `Medium`, `priority-medium`, `Hard`, `sdk`, `backend`, `frontend`, `game`, `memory`, `ai`, `simulation`, `security`, `testing`, `performance`, `devops`, `documentation`, `integration`, `ready`, `blocked`, `needs-changes`, `in-progress`, `needs-review`, `bug`, `enhancement`, `good first issue`, `help wanted`, `priority-high`, `priority-low`. Of these, 24 were new and five already existed; the repository retains its unrelated default labels. The mandatory four are `SWoC27`, `Easy`, `Medium`, `Hard`.

| Milestone | GitHub | Gate |
|---|---|---|
| Core SDK and Developer Experience | [#1](https://github.com/Karthik-Unni/CogniCore/milestone/1) | All linked tasks pass regression tests and preserve compatible SDK calls. |
| Character Intelligence and Decision-Making | [#2](https://github.com/Karthik-Unni/CogniCore/milestone/2) | Offline decision fixtures and restart equivalence pass for opt-in policies. |
| Memory and Social Intelligence | [#3](https://github.com/Karthik-Unni/CogniCore/milestone/3) | Independent relevance fixtures, disclosure boundaries and persistence tests pass. |
| Backend and Client Integrations | [#4](https://github.com/Karthik-Unni/CogniCore/milestone/4) | HTTP/stream contracts, isolation and full-process restart tests pass. |
| Cinematic 3D Game Foundation | [#5](https://github.com/Karthik-Unni/CogniCore/milestone/5) | Real-browser controls, cleanup, accessibility and rendering evidence reviewed. |
| Game Mechanics and Developer Playground | [#6](https://github.com/Karthik-Unni/CogniCore/milestone/6) | An original investigation survives restart and player views exclude private inspector data. |
| Security, Reliability and Performance | [#7](https://github.com/Karthik-Unni/CogniCore/milestone/7) | No unresolved high/critical dependency findings without reviewed release block; privacy tests and reproducible measurements pass. |
| Packaging, Deployment and Release | [#8](https://github.com/Karthik-Unni/CogniCore/milestone/8) | Core-only installed artifacts and backup restore verified; candidate checklist reviewed; no automatic deployment. |

## Every published issue

| ID | Issue | Difficulty |
|---|---|---|
| SDK-01 | [#3 — Validate personality values in direct Character construction](https://github.com/Karthik-Unni/CogniCore/issues/3) | Medium |
| SDK-02 | [#4 — Reject invalid emotion updates without partial mutation](https://github.com/Karthik-Unni/CogniCore/issues/4) | Easy |
| SDK-03 | [#5 — Validate relationship deltas before creating or updating edges](https://github.com/Karthik-Unni/CogniCore/issues/5) | Easy |
| SDK-04 | [#6 — Make memory-store lifecycle and query limits explicit](https://github.com/Karthik-Unni/CogniCore/issues/6) | Easy |
| SDK-05 | [#7 — Introduce stable repository exceptions without breaking callers](https://github.com/Karthik-Unni/CogniCore/issues/7) | Medium |
| AI-01 | [#8 — Add diagnostics for unresolved goal condition paths](https://github.com/Karthik-Unni/CogniCore/issues/8) | Easy |
| AI-02 | [#9 — Define an injectable decision-planner protocol](https://github.com/Karthik-Unni/CogniCore/issues/9) | Medium |
| AI-03 | [#10 — Create reproducible offline decision-quality fixtures](https://github.com/Karthik-Unni/CogniCore/issues/10) | Medium |
| MEM-01 | [#11 — Add an offline memory-retrieval relevance benchmark](https://github.com/Karthik-Unni/CogniCore/issues/11) | Medium |
| SOC-01 | [#12 — Make social-graph export deterministic and cover its edge cases](https://github.com/Karthik-Unni/CogniCore/issues/12) | Easy |
| SOC-02 | [#13 — Offer an opt-in rumor credibility policy using fidelity](https://github.com/Karthik-Unni/CogniCore/issues/13) | Hard |
| SOC-03 | [#14 — Expose private secret-sharing decision reasons](https://github.com/Karthik-Unni/CogniCore/issues/14) | Medium |
| BACK-01 | [#15 — Extract validated runtime settings from the app factory](https://github.com/Karthik-Unni/CogniCore/issues/15) | Medium |
| CLIENT-01 | [#16 — Add a small typed Python HTTP client for worlds and commands](https://github.com/Karthik-Unni/CogniCore/issues/16) | Medium |
| CLIENT-02 | [#17 — Generate TypeScript types from the published API contracts](https://github.com/Karthik-Unni/CogniCore/issues/17) | Medium |
| BACK-03 | [#18 — Cover WebSocket boundary and disconnect recovery cases](https://github.com/Karthik-Unni/CogniCore/issues/18) | Easy |
| SEC-01 | [#19 — Remediate legacy frontend development dependency findings](https://github.com/Karthik-Unni/CogniCore/issues/19) | Medium |
| SEC-02 | [#20 — Add canary-based credential and private-state log regression tests](https://github.com/Karthik-Unni/CogniCore/issues/20) | Easy |
| REL-01 | [#21 — Verify built distributions in an isolated core-only environment](https://github.com/Karthik-Unni/CogniCore/issues/21) | Medium |
| REL-02 | [#22 — Expand provider adapter contracts using deterministic fakes](https://github.com/Karthik-Unni/CogniCore/issues/22) | Hard |
| GAME-01 | [#23 — Author an original Ravenwood scenario definition fixture](https://github.com/Karthik-Unni/CogniCore/issues/23) | Medium |
| GAME-02 | [#24 — Define and validate licensed showcase asset manifests](https://github.com/Karthik-Unni/CogniCore/issues/24) | Medium |
| GAME-03 | [#25 — Implement a small deterministic navigation-graph library](https://github.com/Karthik-Unni/CogniCore/issues/25) | Hard |
| PERF-01 | [#26 — Add reproducible world persistence benchmarks](https://github.com/Karthik-Unni/CogniCore/issues/26) | Medium |
| DEV-01 | [#27 — Add a read-only snapshot inspection command](https://github.com/Karthik-Unni/CogniCore/issues/27) | Medium |
| FE-01 | [#28 — Create an isolated typed React Three Fiber showcase shell](https://github.com/Karthik-Unni/CogniCore/issues/28) | Hard |

## Execution and review order

Start with independent validation, regression coverage, planner/client/asset contracts and benchmarks. Merge repository errors before API error mapping; migrations before persisted policies; generated types before transports; transports before the public store; assets and shell before scene systems; grounded dialogue and object/evidence contracts before investigation UI. Only promote a later candidate after prerequisite PRs merge and its specification is refreshed. Wave depth is not a schedule.

The first wave has no declared shared write files. Later work concentrates on `backend/app.py`, `persistence.py`, `state.py`, `simulation/orchestrator.py` and `rag/vector_store.py`; serialize those owners using the conflict report. Incidental shared exports/lockfiles still require coordination.

Current capabilities include offline configurable characters, emotions, directed relationships, typed memories, goals, rumors, disclosure rules, atomic full-world persistence and authenticated HTTP/recoverable streams. Missing production capabilities include client libraries, grounded replies, scheduling, auth lifecycle/budgets, observability, migrations/save slots, measured large-world performance and the backend-driven cinematic client. Retain the working foundation rather than rewrite it.

## Verification and exclusions

78 local tests passed; 87% SDK coverage; one upstream deprecation warning. Ruff, frontend build/lint, manifest/documentation checks, examples and wheel/sdist build passed. Both infrastructure workflows passed on `b0cb99a`: [backend](https://github.com/Karthik-Unni/CogniCore/actions/runs/53301066818), [contributor validation](https://github.com/Karthik-Unni/CogniCore/actions/runs/53301066939). Final-head status should be checked on the PR.

Python audit found no known issues in auditable dependencies (the unpublished local SDK was skipped). Frontend runtime audit was clean; 13 development findings remain. Graphics compatibility was peer-resolution only, not a browser playtest. No live paid providers were called. Existing SDK/runtime files and tests remain unchanged; `.env.example` remains untracked. No contributor was assigned, no PR approved/merged, and no settings, Vercel deployment or release was changed.
