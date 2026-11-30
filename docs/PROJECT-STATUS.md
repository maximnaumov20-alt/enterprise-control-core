# ECC project status

**Updated:** 2026-11-30  
**Repository:** maximnaumov20-alt/enterprise-control-core  
**Current main:** 496563cc9701b6beec831e395daee1d2f24cf2d8  
**Latest focused audit:** [2026-11-30 post-integration refresh](audits/2026-11-30-post-integration-refresh.md)

## Verified baseline

- Active ruleset **Protect main** (ID 28054326), targeting only refs/heads/main.
- Pull request required; zero approving reviews for the single-maintainer setup; stale approvals dismissed; review threads must be resolved; force-push and branch deletion blocked; no bypass actors.
- Seven strict required checks: test, frontend-build, docker-build, shell-validation, Python dependency audit, Frontend dependency audit, Container image vulnerability scan.
- Only two repository branches remain: main and audit/2026-11-27-followup (the active MFA PR #148 branch). Superseded branches were removed by the exact-SHA cleanup workflow: [run #46372884457](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46372884457).
- Only open pull request: [#148 MFA/auth hardening](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/148). It is 143 commits ahead and 17 behind current main and is **not merge-ready**; do not merge the stacked branch wholesale.

## Recent verified integrations

- **PR #187 — persisted-session token binding:** access tokens must contain a session ID and every request validates session ownership, tenant, token version, revocation and expiry. [ECC CI](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46371625087) and [Security Scan](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46371625188) passed.
- **PR #188 — dependency consolidation:** Vite 8.4, AWS credentials action v6, github-script v9, HTTPX 0.29, Pydantic Settings 2.16.3, Uvicorn 0.54, Psycopg 3.3.9 and PyJWT 2.15.1. [ECC CI](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46372368358), [Security Scan](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46372368406) and [Python lock verification](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46372368585) passed.
- **PR #183 — S3 recovery-evidence retrieval:** verifies metadata and SHA-256, rejects unsafe paths/symlinks, and publishes atomically without overwriting existing files. Offline fake-AWS tests passed in [ECC CI](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46368453111) and [Security Scan](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46368453167).
- **PR #189 — branch cleanup workflow syntax correction:** [ECC CI](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46372693105) and [Security Scan](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46372693263) passed; subsequent cleanup run succeeded.

Earlier integrations in main include session-isolation regression tests (#165), bounded in-memory rate-limit cleanup (#166), strict SPA CSP/browser headers (#167), current project documentation (#168), dependency minimum alignment (#170), deterministic lock verification (#173), frontend stack modernization (#174), and lockfile automation hardening (#185–#186).

## Main capabilities

- FastAPI backend and React 19 / TypeScript 7 / Vite 8.4 frontend, served by Nginx.
- PostgreSQL, SQLAlchemy and Alembic migrations.
- Authentication, admin/editor/viewer authorization and tenant-scoped business APIs.
- Assets, software licences, employees, departments and maintenance requests.
- Persisted login sessions, mandatory JWT session binding, per-session and account-wide revocation, and cross-user isolation tests.
- Redis-backed login rate limiting plus periodic cleanup of expired in-memory fallback buckets.
- Basic audit events.
- Strict SPA CSP and browser security headers; Swagger /docs remains separately scoped and must be restricted at the public edge or disabled if unnecessary.
- Docker Compose, CI, dependency/container security scans, CycloneDX SBOM generation, backup/restore tooling and S3 recovery-evidence retrieval.

## Remaining work

1. **MFA:** implementation and automated tests remain in PR #148, not in main. It is a large stale branch and must be decomposed into small current-main changes. Key provisioning/rotation, operational recovery and controlled deployment validation remain unverified.
2. **Recovery operations:** fake-AWS tests and CI do not prove live S3 IAM, off-host retention/durability, immutable backups, independent key escrow, a real restore drill or measured RPO/RTO.
3. **Independent security review:** no external penetration test or independent assessment has been completed.
4. **Production deployment:** TLS termination, secrets management, network policy, monitoring, alerting, backup scheduling and incident procedures require environment-specific validation.
5. **Licensing/IP:** no final software licence or legally reviewed commercial terms have been published; third-party notices and provenance still need completion.
6. **Audit maturity:** basic audit events exist, but tamper-evident storage and a complete event taxonomy remain future work.

## Readiness estimate

**Estimated commercial-MVP readiness: 54–57% (working midpoint: 55%).** This is a qualitative engineering estimate, not a measured metric, valuation or security guarantee. The increase reflects persisted-session enforcement, S3 evidence tooling, frontend modernization, consolidated dependencies and improved repository controls. The estimate remains limited by MFA integration, independent security review, live recovery validation, production deployment and legal licensing.

## Branch hygiene

The exact-SHA cleanup workflow removes merged branches and explicitly superseded branches only when PR provenance, expected branch head and replacement/main evidence match. It preserves open PR heads and changed refs. The verified branch count is currently two; do not create stacked branches for the same feature.
