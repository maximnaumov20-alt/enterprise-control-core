# ECC project status

**Updated:** 2026-11-30 after PR #164 merge and branch cleanup  
**Repository:** `maximnaumov20-alt/enterprise-control-core`  
**Current main:** `cdae4d95e7d45ec3a79a054882b603444c51a9bc`  
**Full technical audit:** [2026-11-30](audits/2026-11-30-full-audit.md)

## Current baseline

- `main` is protected according to the GitHub branches API.
- ECC CI on current main: [success](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46359498006).
- ECC Security Scan on current main: [success](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46359498110).
- Safe merged branch cleanup: [success](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46359498027).
- No production deployment, independent penetration test or production-data validation is claimed.

## Repository hygiene

- **11 branches remain:** `main`, 9 open-PR heads and one orphan Dependabot branch.
- **9 open PRs:** #160, #157, #155, #154, #153, #148, #138, #137 and #136.
- PR #164 was squash-merged as commit `cdae4d95e7d45ec3a79a054882b603444c51a9bc`.
- After PR #164 merge, the cleanup workflow reduced branch refs from 29 to 11: 18 superseded/retired refs removed. Open PR heads, `main` and the unique Dependabot branch were retained.
- Cleanup run: [46359498027](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46359498027).

## Product baseline

Main currently contains:
- FastAPI backend and React/TypeScript frontend;
- PostgreSQL, SQLAlchemy and 13 Alembic migrations through `0013_auth_sessions`;
- authentication, admin/editor/viewer authorization, tenant-scoped business APIs;
- assets, software licences, employees, departments and maintenance requests;
- persisted login sessions, session revocation and basic audit events;
- Docker Compose, Nginx gateway, Redis-backed login rate limiting;
- CI, dependency/container scans, provisional image SBOMs and backup/restore tooling.

MFA implementation, encrypted TOTP storage, recovery codes, replay protection, browser E2E and PostgreSQL MFA concurrency coverage remain in open PR #148, not in main. The PR now configures browser E2E to run on pushes to main after integration. The latest PR #148 head is `372ba49111568d75442d60e3604104f89a75ea80`; its current ECC CI, Security Scan, browser E2E and PostgreSQL concurrency workflows were still running at the last check.

## Open pull-request queue

| PR | Scope | Last observed validation |
|---|---|---|
| [#160](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/160) | Consolidated frontend stack upgrades | Previous head CI/Security passed; branch is 3 commits behind main |
| [#157](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/157) | Compatible Python dependency updates | Previous head CI/Security passed; branch is 3 commits behind main |
| [#155](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/155) | GitHub Actions and lockfile verification | Previous head checks passed; branch is 3 commits behind main |
| [#154](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/154) | S3 recovery-evidence retrieval | Previous head CI/Security passed; branch is 3 commits behind main |
| [#153](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/153) | Expired in-memory rate-limit bucket cleanup | Previous head CI/Security passed; branch is 3 commits behind main |
| [#148](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/148) | Consolidated MFA/auth hardening/audit stack | Current head checks running; 143 commits ahead and 3 behind main |
| [#138](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/138) | Session ownership and revocation tests | Previous head CI/Security passed; branch is 3 commits behind main |
| [#137](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/137) | CSP and browser security headers | Previous head CI/Security passed; branch is 3 commits behind main |
| [#136](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/136) | Governance, audit and project-status documentation | Current head CI/Security passed; 30 commits ahead and 3 behind main |

All nine open PR branches are currently behind main by three commits. The repository ruleset requires up-to-date branches, so do not merge these PRs until their changes have been safely reconciled with current main and fresh required checks pass. PR #148 has a particularly large stacked history and needs careful integration review.

## Main protection

The live GitHub Rulesets API confirms active ruleset `Protect main` (ID `28054326`) targeting only `refs/heads/main`. It requires PRs, 0 approving reviews, stale-review dismissal, review-thread resolution, seven strict required checks (`test`, `frontend-build`, `docker-build`, `shell-validation`, `Python dependency audit`, `Frontend dependency audit`, `Container image vulnerability scan`), deletion and force-push restrictions, and has no bypass actors. Browser E2E and MFA PostgreSQL concurrency are not among the seven required checks. No direct-push negative test has been attempted against main.

## Release blockers

- Independent security review and penetration testing.
- MFA reviewed, integrated and validated on main.
- Live off-host backup/restore and encryption-key recovery drill; measured RPO/RTO.
- Final legal review of ownership, Community/Commercial licence and third-party dependency/assets provenance.
- Release SBOM and third-party notices for exact shipped artefacts.
- Main-branch browser E2E and operational acceptance after PR #148 integration.

## Readiness

**Estimated commercial-MVP readiness: 45–50% (qualitative estimate).** ECC has a substantial feature and CI foundation, but remains unsuitable for sensitive or business-critical production data until the release blockers are closed.
