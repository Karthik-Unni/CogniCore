# Maintainer workflow

Karthik Unnikrishnan retains final architectural, assignment, review and merge authority. Automation prepares evidence; it never assigns contributors, chooses arbitrary difficulty, approves, merges or closes their PRs.

## Before assignment

Inspect the issue's existing implementation, acceptance criteria, dependency state and [write-conflict report](../swoc/CONFLICTS.md). Confirm prerequisite PRs are merged—not merely closed issues—and their contracts match the dependent specification. Refresh stale file references. Promote `blocked` to `ready` only after review. Do not assign two changes to the same core file concurrently without an agreed merge order.

Contributors comment with an approach before assignment. Normally one active issue per contributor. Mark assigned work `in-progress`; when a PR is ready use `needs-review`, then `needs-changes` when needed. The flexible response/reassignment policy is in [participation](../swoc/PARTICIPATION.md). No automated inactivity closures or competitive duplicate submissions.

## Review and merge

Use the [review checklist](REVIEW.md). Verify exact `SWoC27` plus one difficulty label on the **PR**, not only its issue. The read-only metadata check detects missing/conflicting labels on a declared program PR but never applies them. Re-evaluate scope/difficulty fairly if implementation changes materially. Check actual behavior and maintain compatibility; CI alone is insufficient.

After maintainer-approved merge, record completion in the manifest with the merged PR URL/commit, refresh dependent specs and publish the next reviewed wave. Do not automatically interpret a closed issue as completion. Keep milestones as engineering completion gates, not calendar promises. Use GitHub issue/PR filters for assignment and review queues; avoid a separate contributor database.

## Administration tooling

`python -m tools.swoc validate` performs offline quality and reference checks. `plan` is a dry run. `publish --apply --repo Karthik-Unni/CogniCore --wave 1` creates only the approved initial wave, labels and milestones. It is deliberately limited to wave one; future waves require a reviewed tooling/manifest update. `verify` authenticates and checks remote labels, milestones and issue metadata. `render` updates the index and conflict/dependency artifacts after manifest changes.

Authentication uses the existing Git credential helper in memory (or an explicitly provided `GH_TOKEN`), never a committed token. Use a repository-scoped credential with issues write and metadata read for publishing; PR creation additionally needs pull requests write. The current account may have broader rights, but tooling only calls the documented endpoints. GET retries are bounded; ambiguous write failures stop and require an idempotent rerun. Stable hidden issue markers and full open/closed inventory prevent duplicates. The manifest is saved atomically after each successful creation.

## Proposed settings — approval required

Enable GitHub private vulnerability reporting so reporters can use the preferred private form. Until then, use the approved email in [SECURITY](../../SECURITY.md). Do not change this setting silently.

Propose a main ruleset requiring PRs, applicable successful backend/contributor checks, resolved conversations, and blocking force pushes/deletion. Preserve an explicit owner/admin bypass and test the rule before enforcing it; avoid a required-review configuration that prevents the sole maintainer from merging their own administrative work. Required check names must match observed completed jobs, including both OS matrix jobs. Consider owner review for contracts, state, persistence, authorization and workflow changes. No ruleset or branch protection is enabled by this PR.

Do not deploy the legacy frontend, reactivate Vercel, publish packages/releases, enable paid services or execute untrusted fork code with secrets. Sensitive findings stay private. No auto-merge or auto-approval tooling is permitted.
