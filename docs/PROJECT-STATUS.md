# ECC project status

**Updated:** 2026-11-30 (repository hygiene follow-up)  
**Repository:** `maximnaumov20-alt/enterprise-control-core`  
**Stable baseline:** `main` at `16bf045de4142df0c9c65d086c07798edb4a3874`

This is the current operating snapshot. Historical audit reports remain unchanged; use this page for the latest repository and delivery status.

## Current baseline

- `main` has not changed during this development pass.
- ECC CI on the recorded main SHA: [success](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/45559302379).
- ECC Security Scan on the recorded main SHA: [success](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/45559302309).
- No production deployment or production-data validation is claimed.

## Main protection

The active **Protect main** ruleset (ID `28054326`) was read directly from the GitHub Rulesets API on 2026-11-30.

- Target: `refs/heads/main`; enforcement: active.
- Required approving reviews: **0** (single-owner development configuration).
- Required status checks: **7**, with strict up-to-date-branch policy:
  `test`, `frontend-build`, `docker-build`, `shell-validation`, `Python dependency audit`, `Frontend dependency audit`, `Container image vulnerability scan`.
- Pull requests and review-thread resolution remain required.
- Stale reviews are dismissed on push.
- Branch deletion and force pushes are blocked.
- No bypass actors are configured.
- Extra approval for unattributed changes remains enabled.

AI review comments are advisory and are not independent human approval. The zero-approval setting does not establish that the code has received an independent security review.

## Active pull-request queue

All listed PRs are open and unmerged. CI results below are tied to the exact SHA shown; a green result does not mean the change is merged or production-accepted.

| PR | Scope | Head SHA | Latest recorded validation |
|---|---|---|---|
| [#148](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/148) | Consolidated MFA, auth hardening, tenant isolation and audit stack | `069a0172e2e2373f024a63b933573c7eaf4b20e7` | ECC CI, Security Scan, browser E2E and PostgreSQL concurrency: all success |
| [#137](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/137) | Frontend CSP and browser security headers | `ab33f6014e0a90cd9ff0e703298b31fa0499ff13` | ECC CI and Security Scan: success |
| [#138](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/138) | Same-tenant session listing and cross-user revocation tests | `d67c7a0376ac1e477481ffcee6bf7889093317fb` | ECC CI and Security Scan: success |
| [#153](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/153) | Expired in-memory login rate-limit bucket cleanup | `18e85ca86e780056b7dd5d5f86527ccbfda3207c` | ECC CI and Security Scan: success |
| [#154](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/154) | Verified S3 recovery-evidence retrieval | `864351aa1742b141b63dc673132049abd7ac5ba6` | ECC CI and Security Scan: success |
| [#155](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/155) | GitHub Actions/dependency workflow consolidation and lock verification | `766b55821eb6fe8c4b1cde256e8842478af5a4d3` | Lock verification, ECC CI and Security Scan: success |
| [#157](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/157) | Compatible Python dependency minimums | `a75e5ffd016f570d3ce32bcc0d3db9888e82c732` | ECC CI and Security Scan: success |
| [#160](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/160) | Consolidated frontend/toolchain upgrade | `9f23d220a8d5fa44d7e2f83a6311131b629c18e8` | ECC CI and Security Scan: success |
| [#161](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/161) | Automated AI PR reviewer | `80de5e139337a4a944a8ee0b949ac99799edbb84` | ECC CI and Security Scan: success; PR remains Draft and reviewer workflow activation is not yet proven |
| [#136](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/136) | Repository governance, README, roadmap, audit documentation and runbook discoverability | Current PR head (see live checks) | Validation must pass on the latest head before merge; historical green runs on earlier SHAs are not current evidence |

### Queue decisions

- PR #143's four documentation changes (README, roadmap, audit addendum and 2026-11-29 full audit) are being consolidated into PR #136. PR #143 is closed as superseded; its branch is retained for traceability. This removes a stacked dependency rather than losing its documentation.
- PR #138 is **not** a duplicate of #148: #138 adds same-organization cross-user session listing/revocation coverage; #148's corresponding regression is cross-tenant revocation coverage. Keep both until the combined test coverage is reviewed.
- PR #161 stays Draft until its workflow is activated from the base branch and a real GitHub Models run is observed. Its existing ECC CI and Security Scan do not prove the AI reviewer workflow works.
- No PR is merged by this status update.

## Branch hygiene

The GitHub branches API returned **143 branch refs**: `main`, 10 open-PR heads and **132 refs not attached to an open PR**.

**Ancestry comparison completed for all 132 non-PR refs** against `main`. Selected historical MFA refs were additionally compared with PR #148 to distinguish superseded work from unique changes.

### Confirmed cleanup candidates

These branches have no unique change that needs to be ported before eventual removal:

| Branch | Evidence | Classification |
|---|---|---|
| `ci/verify-python-lockfile-drift` | 0 commits ahead, 27 behind `main` | Fully superseded |
| `dependabot/github_actions/actions/checkout-7` | Its `actions/checkout@v7` updates are already present in PR #155; its older workflow snapshots omit newer main checks | Superseded by #155 |
| `fix/no-op-employee-update-audit-main` | No-op employee audit regression is covered by current `main`; branch code predates current version checks and transaction handling | Superseded |
| `fix/no-op-maintenance-license-audit` | No-op maintenance and license audit tests are covered by current `main`; branch code is substantially behind current implementation | Superseded |
| `fix/no-op-user-update-audit-main` | No-op user audit regression is covered by current `main`; branch code predates current version checks and transaction handling | Superseded |
| `feat/mfa-enrollment-login-recovery` | 0 commits ahead of PR #148 | Superseded by #148 |
| `feat/mfa-frontend-flow` | 0 commits ahead of PR #148 | Superseded by #148 |
| `docs/refresh-mfa-roadmap-status` | 0 commits ahead of PR #148 | Superseded by #148 |

These are **candidates**, not deleted refs. Before deletion, verify no external automation, deployment, release, or personal workflow still references them.

### Retain for now

The remaining historical refs were compared and contain unique or diverged work that cannot be safely discarded based on ancestry alone. They include changes related to:
- backend transaction boundaries, optimistic locking and audit snapshots;
- tenant isolation, RBAC and authentication regressions;
- backup/restore, S3 transfer and recovery-drill coverage;
- trusted-proxy validation and deployment hardening;
- runtime monitoring and container readiness;
- dependency lock generation and frontend/API readiness.

Several branches have old snapshots that differ from current `main`; their unique commits must be checked against the active PR queue before porting or deleting. No branch was removed as part of this pass.

### Current limitations and next cleanup action

- **132/132** non-PR branch refs have been ancestry-compared.
- **8** branches are confirmed superseded candidates listed above.
- The other **124** refs remain retained pending unique-change mapping or because they contain potentially useful work.
- The connected GitHub integration exposes branch creation and ref updates but no branch-delete operation. Deletion was therefore not attempted.
- No new branches were created, no PRs were merged, and `main` was not changed.

## Remaining release blockers

- Independent security review of authentication, MFA, tenant isolation, migrations and deployment boundaries.
- Live non-production S3/IAM upload and retrieval plus an off-host PostgreSQL restore drill.
- Measured recovery objectives (RPO/RTO), retention and key-custody/rotation procedures.
- Validation of production proxy, Redis and secret-management configuration.
- Dependency/source provenance, SBOM and legal review of licensing/IP and third-party notices.
- A controlled deployment and operational acceptance checklist.

**Current assessment:** development and CI are active; this is not a production-ready or commercially releasable build.
