# SWoC contributor-program delivery

The repository assessment, architecture, contributor policies, full issue specifications and administration tooling are prepared on `feat/swoc27-contributor-program`. The baseline implementation remains unchanged. Publication details will be recorded after authenticated verification.

The complete [backlog index](README.md) contains every issue URL once published. There are 80 candidate specifications: 9 Easy, 39 Medium, 32 Hard. The first wave contains 26 independent tasks: 7 Easy, 15 Medium, 4 Hard. The remaining 54 stay local and blocked; later-wave estimates and acceptance criteria must be refreshed when prerequisite contracts merge.

Immediate maintainer decisions: review the infrastructure PR before assigning work; consider enabling private vulnerability reporting; approve a main ruleset that preserves owner access; prioritize dependency remediation and foundational validation. These settings are proposed, not enabled. Review policies require one active issue per contributor, an approach before assignment, focused PRs, exact program labels and final maintainer judgment.

Production blockers remain: legacy frontend security/integration, static authentication lifecycle and budgets, unbounded memory growth within a bounded snapshot, full-snapshot polling costs, absent client/showcase integration, incomplete provider/installed-artifact verification, and unproven operational deployment/release procedures. See [assessment](ASSESSMENT.md), [architecture](../ARCHITECTURE.md), [roadmap](../../ROADMAP.md), [dependencies](DEPENDENCIES.md), [conflicts](CONFLICTS.md), [verification](VERIFICATION.md), [workflow](../maintainers/WORKFLOW.md) and [review](../maintainers/REVIEW.md).
