## Problem and result

The merged CogniCore SDK/runtime foundation needs a contributor program with actionable engineering scopes and safe review boundaries. This change establishes that infrastructure: an evidence-based assessment, three-product architecture, contributor policies and templates, and 80 researched issue specifications. The initial 26 independent tasks are published; the remaining 54 stay dependency-blocked in the roadmap.

Python remains authoritative. Existing SDK/runtime implementation, integration behavior, tests, MIT license and third-party notices are preserved. The Agensi README link is retained. This is maintainer infrastructure work, not an SWoC credit claim or implementation of the future game.

## Included

- README, roadmap, architecture, SDK/backend quick starts, Windows/Linux setup, testing, security/conduct policies, changelog and issue/PR templates.
- Fair assignment policy, one active issue normally, approach before assignment, flexible progress guidance, responsible AI use and a comprehensive maintainer review checklist.
- Full stable-ID manifest, dependency graph, declared write-conflict report, exact labels and eight milestone completion gates.
- Explicit idempotent GitHub tooling with full open/closed inventory, collision checks, atomic checkpoints, bounded read retries and no automatic ambiguous-write retry.
- Read-only contributor CI and 20 regression tests for the administration tooling. Automation never assigns, approves, merges or chooses arbitrary difficulty.

## Verification

- 78 local tests passed: 58 existing SDK/backend/integration tests plus 20 tooling cases; 87% SDK statement coverage and one upstream Starlette/httpx deprecation warning.
- Existing and tooling-specific Ruff lint/format checks passed.
- All 80 specifications, required sections, references, local documentation links, dependency cycles and first-wave write isolation validated.
- README/SDK Python examples executed; wheel and sdist built in isolation.
- Legacy frontend build/lint passed; inline prototype script remains outside meaningful lint coverage.
- Auditable installed Python dependencies: zero findings; local unpublished SDK skipped by pip-audit. Frontend runtime audit: zero; development audit: 13 findings (2 critical, 6 high, 5 moderate), tracked as a release blocker.
- Proposed graphics dependencies passed strict peer resolution in an ignored directory; no browser/game runtime validation is claimed.
- GitHub backend and contributor workflows passed on the initial infrastructure commits; consult the latest PR checks for the final head.

## Publication and review boundaries

The [delivery report](https://github.com/Karthik-Unni/CogniCore/blob/feat/swoc27-contributor-program/docs/swoc/DELIVERY.md) and [backlog index](https://github.com/Karthik-Unni/CogniCore/blob/feat/swoc27-contributor-program/docs/swoc/README.md) contain every published issue URL, milestone and distribution. First wave: 7 Easy, 15 Medium, 4 Hard. All issues remain unassigned; review this PR before assigning work. Basic housekeeping is completed here rather than issued for contribution counts.

Private vulnerability reporting is currently disabled. SECURITY and Code of Conduct use the owner's approved confidential email, discourage public sensitive reports and promise no fixed response/resolution deadlines. Enabling private reporting and a main ruleset that preserves owner access are proposed decisions requiring approval; no settings were changed.

No main merge, force push, release, deployment, Vercel change, paid model call or full game implementation. The pre-existing untracked environment example, virtual environments, databases, caches and credentials are excluded from commits. Karthik retains final architecture, review and merge authority.
