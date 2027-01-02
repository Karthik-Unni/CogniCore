# Pull request review checklist

Use this checklist alongside the linked issue. Record evidence and unresolved concerns; do not approve solely because CI is green.

- [ ] Correct issue, assignment and exact program labels (`SWoC27` plus one of `Easy`, `Medium`, `Hard`) when eligible.
- [ ] Scope matches acceptance criteria; no duplicate feature, unrelated churn, artificial micro-split or excessive responsibility.
- [ ] Correctness, validation, failure handling and edge cases are supported by meaningful tests.
- [ ] Architecture preserves Python authority, offline behavior and public compatibility; migrations are explicit.
- [ ] Authorization, world isolation, privacy and safe text rendering hold on success and failure paths.
- [ ] Secrets, environment files, local databases and caches are absent from the diff and logs.
- [ ] Documentation explains changed behavior; dependency versions, licenses and asset provenance are reviewed.
- [ ] Performance implications are measured where relevant; complexity and duplication are justified.
- [ ] Regression tests fail for the original defect and pass for the intended behavior.
- [ ] Contributor can explain the implementation, including AI-assisted sections.

For frontend changes, verify actual browser behavior, responsive layouts, keyboard/screen-reader access, console errors, loading/failure/recovery states, safe narrative rendering and correct backend integration. Check rendering cost and resource cleanup where relevant; a build is not a playtest.

For game changes, test controls, animation transitions, collision, movement, camera ownership, interactions, reconnect/reconciliation and asset attribution in the intended scene. Follow applicable installed Game Studio and Three.js skills and provide reproducible browser evidence.

For intelligence changes, check deterministic seeds and clocks, algorithm boundary cases, reproducible evaluation, provider failure handling, offline behavior and persistence of all new state. Evaluate relevance/decision improvements against independent fixtures rather than anecdotes. Do not require or expose private model chain-of-thought.

For storage/API changes, review concurrency, atomic rollback, restart, migration fixtures, idempotency and public/private DTO boundaries. For workflows, check permissions and event context: untrusted contribution code must never execute with repository secrets or write privileges.

Request focused changes with concrete reasons. Distinguish blockers from suggestions. Karthik makes the final review/merge decision; review assistants provide evidence and cannot automatically approve or merge.
