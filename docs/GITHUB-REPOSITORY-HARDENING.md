# GitHub repository hardening

## Current configuration (verified 2026-11-30)

Repository configuration is partly outside the source tree. A workflow file, CODEOWNERS file or pull-request template cannot by itself prevent direct pushes to `main`; GitHub administrator settings enforce these rules.

The repository has an active branch ruleset named **Protect main** (ruleset ID `28054326`). The live ruleset API response confirms that its only target is `refs/heads/main`, with no excluded refs.

The active ruleset currently enforces:

- pull requests before merging;
- zero required approving reviews (single-owner configuration; AI comments are advisory and do not count as approvals);
- dismissal of stale approvals after new commits;
- resolution of review conversations;
- required status checks, with branches required to be up to date;
- branch deletion blocked;
- non-fast-forward updates (force pushes) blocked;
- no bypass actors;\n- extra approval for unattributed changes remains enabled.

The seven required status checks are:

- `test`
- `frontend-build`
- `docker-build`
- `shell-validation`
- `Python dependency audit`
- `Frontend dependency audit`
- `Container image vulnerability scan`

Do not add `archive-recovery-evidence` as a required PR check: it runs only for successful pushes to `main`, not for pull requests.

**Operational consequence (verified 2026-11-30):** the ruleset does not require a human approving review for ordinary PRs. All seven status checks, strict up-to-date branches, review-thread resolution, deletion/force-push restrictions and the no-bypass policy remain active. AI review comments are advisory and are not independent human approval. The `require_extra_approval_for_unattributed_changes` rule remains enabled; this is a separate safeguard for unattributed changes.

The classic branch-protection endpoint may be unavailable to a connected integration. That does not mean the active ruleset is inactive; the repository rulesets API was read successfully.

## Ongoing administrator checks

In **Settings → Rules → Rulesets → Protect main**:

1. Keep enforcement set to **Active** and target exactly `refs/heads/main`.
2. Keep **Require a pull request before merging**, zero required approving reviews under the current single-owner policy, dismissal of stale reviews, review-thread resolution, deletion restriction and force-push restriction enabled.
3. Keep the seven required status checks aligned with actual workflow job names. Recheck them whenever workflow job names change.
4. Keep the up-to-date-branch requirement only while the team can regularly update feature branches without bypassing the checks.
5. Do not grant routine bypass to administrators or automation. Keep any emergency bypass narrow, documented and audited.

If using classic branch protection as well, first understand how it combines with this ruleset. Avoid maintaining conflicting rules.

## Additional repository settings

- Enable private vulnerability reporting in the Security tab if available.
- Enable Dependabot alerts and security updates where supported.
- Enable secret scanning and push protection where supported by the account/repository plan.
- Restrict Actions permissions to read-only by default. Grant write permissions only to workflows that need them.
- Require approval for workflows from first-time contributors.
- Keep the default branch as `main`; remove stale branches only after PRs are integrated or their unique commits are safely preserved.
- Review outside collaborators and deploy keys periodically.
- Store deployment credentials only in narrowly scoped GitHub environments or an external secret manager. Never put secrets in repository variables, source files, issue comments or workflow logs.

## Verification record

The live ruleset was read on 2026-11-30. Its returned configuration showed:

- enforcement: `active`;
- target: `refs/heads/main`;
- zero required approving reviews;
- stale approvals dismissed on new commits;
- review-thread resolution required;
- seven required status checks with strict up-to-date policy;
- deletion and non-fast-forward updates blocked;
- no bypass actors.

This verifies the configured ruleset, not a live negative test of every behavior. A direct-push rejection and a blocked merge with a failing required check should be tested only in a safe test branch or repository, never by deliberately damaging `main`.

## Scope

This document records the configuration visible through the repository rulesets API on 2026-11-30. It does not prove that every additional GitHub account-level feature (private vulnerability reporting, secret scanning, push protection or collaborator restrictions) is enabled. Those settings must be checked separately in the GitHub UI.
