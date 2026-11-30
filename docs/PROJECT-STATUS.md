# ECC project status

**Updated:** 2026-11-30  
**Repository:** `maximnaumov20-alt/enterprise-control-core`  
**Current main:** `63f2506ee9b8005d06a681dccb75d860c334efbe`  
**Latest focused audit:** [2026-11-30 main refresh](audits/2026-11-30-main-refresh.md)

## Verified baseline

- Active ruleset **Protect main** (ID `28054326`), targeting only `refs/heads/main`.
- PR required; zero approving reviews (single-maintainer setup); stale approvals dismissed; review threads resolved; force-push and branch deletion blocked; no bypass actors.
- Seven strict required checks: `test`, `frontend-build`, `docker-build`, `shell-validation`, `Python dependency audit`, `Frontend dependency audit`, `Container image vulnerability scan`.
- PR #167 merged as `63f2506ee9b8005d06a681dccb75d860c334efbe`. [ECC CI](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46366524013) and [Security Scan](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46366523978) passed.
- PR #166 rate-limiter cleanup merged as `4f0bb3f51e0a59321fea318091f42a1d34f43f51`. [CI](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46366183402) and [Security](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46366183394) passed.
- PR #165 session-isolation tests are in main history and passed their CI/Security workflows.

## Main capabilities

FastAPI backend; React/TypeScript frontend; PostgreSQL, SQLAlchemy and Alembic; authentication and tenant-scoped roles/APIs; assets, software licences, employees, departments and maintenance requests; persisted login sessions and revocation; Redis login rate limiting plus cleanup of expired in-memory fallback buckets; basic audit events; strict SPA CSP and browser security headers; Docker Compose, CI, dependency/container scans, SBOM and backup/restore tooling.

## Open pull-request queue

These remain candidates, not released functionality. Earlier green checks are not current-main validation until exact head status and ancestry are rechecked.

| PR | Scope | Next action |
|---|---|---|
| [#148](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/148) | MFA/auth hardening/audit | Deep review and safe integration plan; do not merge wholesale |
| [#154](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/154) | S3 recovery-evidence retrieval | Review and reconcile onto current main |
| [#155](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/155) | GitHub Actions and lock verification | Review permissions/tooling and reconcile |
| [#157](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/157) | Python dependency minimums | Verify against lockfiles and audit |
| [#160](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/160) | React/Vite/Node/Nginx stack | Compatibility review and fresh checks |
| [#136](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/136) | Governance/docs | Superseded by this current-main documentation port |

## Readiness and limits

ECC remains early-development software, not production-ready. No production deployment, independent penetration test, external security review, real-provider S3 recovery, measured RPO/RTO, key recovery drill or legal licensing review is claimed. CI success is not a security certification.

## Branch hygiene

Delete a branch only after unique commits are merged or safely preserved, its PR is closed/superseded, and the head is confirmed unused. Never force-reset a branch merely to make it appear current.
