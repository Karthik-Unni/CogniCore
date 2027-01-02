# CogniCore 2.0 roadmap

The SDK/runtime foundation is implemented and merged; the cinematic showcase remains future contributor work. This roadmap is a dependency plan, not a release-date promise. Karthik Unnikrishnan retains final architectural and merge authority.

| Milestone | Completion gate |
|---|---|
| Core SDK and Developer Experience | Direct-constructor validation, lifecycle/errors and safe developer utilities have regression coverage |
| Character Intelligence and Decision-Making | Planner contracts, eligibility and optional persisted policies behave deterministically |
| Memory and Social Intelligence | Retrieval is evaluated; consolidation/retention preserve provenance; social/dialogue policies respect knowledge boundaries |
| Backend and Client Integrations | Typed clients recover correctly; lifecycle/idempotency/migrations/saves have restart tests |
| Cinematic 3D Game Foundation | Original scene, input, physics, camera, licensed assets and measured rendering pass browser tests |
| Game Mechanics and Developer Playground | One original investigation runs through Python; authorized inspector remains separate from player data |
| Security, Reliability and Performance | Dependency findings addressed, authorization/privacy regressions pass, budgets and benchmark evidence reviewed |
| Packaging, Deployment and Release | Built artifacts work in isolation; backup/restore and release checklist verified; maintainer explicitly approves publication |

Start with the 26 independent ready candidates in the [backlog index](docs/swoc/README.md). The remaining 54 are not available for assignment until prerequisites are merged and contracts reviewed. Wave numbers are dependency depth, not dates or permission to start automatically. Shared-file work must be serialized even when its dependencies are complete.

```mermaid
flowchart TD
  Core[SDK validation / errors / protocols] --> Policies[Memory and decision policies]
  Core --> Runtime[Errors / migrations / idempotency]
  Contracts[Generated client types] --> Clients[HTTP / recoverable streams]
  Shell[Scene shell / asset manifest / navigation graph] --> Scene[Controllers / loading / camera]
  Clients --> State[Authoritative public store]
  Runtime --> State
  Policies --> Gameplay[Grounded dialogue / investigation]
  State --> Gameplay
  Scene --> Gameplay
  State --> Inspector[Separately authorized inspector]
  Quality[Audits / tests / benchmarks / packaging] --> Gates[Release review]
  Gameplay --> Gates
  Inspector --> Gates
```

Release blockers include the undeployed legacy frontend's security/integration problems, static authentication without expiry/revocation/budgets, no production scheduling/observability, full-snapshot polling costs, bounded history and snapshot growth, incomplete provider/packaging coverage, and no verified original 3D client. Do not infer production readiness from passing unit tests or a clean runtime-only audit.

Branch protection/rulesets and private vulnerability reporting are proposed administrative decisions, not silently enabled settings. Public production deployment, Vercel changes, release publication and paid integrations require explicit maintainer approval.
