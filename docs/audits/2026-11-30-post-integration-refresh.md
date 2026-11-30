# ECC: post-integration main-branch audit

- **Date:** 2026-11-30
- **Repository:** maximnaumov20-alt/enterprise-control-core
- **Reviewed main commit:** 496563cc9701b6beec831e395daee1d2f24cf2d8
- **Scope:** current-main integrations, required CI/security checks, branch cleanup, open PR inventory and known operational limitations.
- **Limitations:** focused repository audit, not a line-by-line penetration test or independent external assessment. No production data, secrets or customer systems were accessed.

## Executive summary

ECC has advanced materially since the earlier audit snapshot. The current main branch now includes:
- persisted session isolation tests and mandatory JWT-to-session binding;
- periodic cleanup of expired in-memory login-rate-limit buckets;
- strict SPA CSP and additional browser security headers;
- React 19/Vite 8.4/TypeScript 7 frontend modernization;
- refreshed Python dependency minima, HTTPX 0.29 and deterministic hash-lock verification;
- S3 recovery-evidence retrieval with metadata/SHA-256 verification, unsafe-path and symlink rejection, and atomic no-overwrite publication;
- exact-SHA branch cleanup for merged and superseded branches.

The latest dependency consolidation (PR #188) passed all required checks and the dedicated lock verification:
- [ECC CI #46372368358](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46372368358) — success.
- [Security Scan #46372368406](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46372368406) — success.
- [Python lock verification #46372368585](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46372368585) — success.

Mandatory persisted-session token binding (PR #187) passed [ECC CI #46371625087](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46371625087) and [Security Scan #46371625188](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46371625188).

The safe branch cleanup workflow completed successfully in [run #46372884457](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46372884457). It removed stale/superseded refs only after exact-head and provenance checks. The current branch inventory contains exactly main and the active MFA branch for PR #148.

## Main protection

The active ruleset **Protect main** (ID 28054326) targets refs/heads/main. Its verified configuration requires a PR, zero approving reviews for the single-maintainer workflow, dismissal of stale approvals, resolution of review threads, seven strict required checks, and blocks force-push and branch deletion. No bypass actors are configured.

Required checks:
- test
- frontend-build
- docker-build
- shell-validation
- Python dependency audit
- Frontend dependency audit
- Container image vulnerability scan

Browser E2E and MFA PostgreSQL concurrency remain additional workflows, not required checks.

## Confirmed progress

### Authentication and sessions
- Access tokens now require a non-empty sid claim.
- Every authenticated request validates the persisted session, ownership, tenant, token version, revocation and expiry.
- Tokens without a session ID and tokens borrowing another user's session are rejected.
- Session ownership/revocation regression tests remain in main.
- Logout is session-scoped; account-wide logout uses the dedicated logout-all endpoint.

### Frontend security and dependencies
- The SPA CSP excludes inline script/style allowances and third-party CDN dependencies.
- Browser headers include content-type sniffing protection, referrer policy, frame protection, permitted-cross-domain policy, DNS-prefetch control, same-origin resource policy and restrictive Permissions Policy.
- Swagger /docs intentionally does not inherit the SPA-only CSP; restrict it at the public reverse proxy or disable it where unnecessary.
- Frontend uses React 19, Vite 8.4, TypeScript 7 and Node 26. Required CI and Docker builds use the committed npm lockfile with npm ci.
- Python runtime/dev locks are hash-pinned; lock verification checks reproducible output. HTTPX 0.29 and the refreshed runtime minimums are in main.
- Dependency audits and container scans passed on the recorded PR #188 head.

### Backup and recovery
- Local backup/restore code and PostgreSQL Compose smoke tests run in CI.
- The S3 evidence downloader validates expected object names, metadata and SHA-256, rejects unsafe path/symlink destinations, and publishes files atomically without overwriting.
- This tool retrieves recovery evidence documents; it does not restore PostgreSQL.
- Fake-AWS tests are not proof of live IAM policy, S3 retention/durability, off-host availability or measured recovery objectives.

### Repository governance
- Main is protected by the active ruleset described above.
- The branch cleanup workflow requires exact SHA, same-repository PR provenance or an explicit reviewed orphan allowlist, and protects open PR heads.
- Branch inventory is reduced to two refs: main and the active MFA branch.
- The frontend bootstrap lockfile workflow that repeatedly failed to create PRs was removed; required CI already validates the committed npm lock via npm ci.
- Python lock generation pushes a dedicated branch when lock content changes. Repository policy does not permit the workflow token to create PRs, so PR creation is handled separately; the workflow emits a warning rather than failing the lock generation job.

## Open integration queue

Only **PR #148** remains open. It is a 143-commit stacked branch, 17 commits behind current main, and is not merge-ready. Its MFA implementation, encrypted secret storage, recovery codes, rate limiting, concurrency tests and frontend flow must be re-reviewed and decomposed into small current-main changes. Do not merge the whole branch.

## Risks and unverified areas

1. **No independent security review or penetration test.** Automated CI and ChatGPT-assisted review are not an independent external assessment.
2. **MFA is not integrated into main.** Do not advertise MFA as a released capability.
3. **Recovery is not operationally proven.** CI and fake-AWS tests do not establish live S3 IAM, off-host restore capability, retention guarantees, independent key escrow or measured RPO/RTO.
4. **Production deployment is unverified.** TLS, secrets management, network policy, monitoring, alerting, backup scheduling and incident response need environment-specific validation.
5. **Licensing/IP is unresolved.** No final software licence or legally reviewed commercial terms; third-party notices and provenance need completion.
6. **Swagger /docs exposure.** Restrict at the public edge or disable if unnecessary.
7. **Audit maturity.** Basic audit events are implemented; tamper-evident storage and a complete event taxonomy remain outstanding.

## Readiness estimate

**Estimated commercial-MVP readiness: 54–57% (working midpoint: 55%).** This is a qualitative engineering estimate, not a measured metric, valuation or security guarantee. It reflects session-bound tokens, S3 evidence tooling, frontend modernization, dependency consolidation and repository hygiene. The estimate remains limited by MFA integration, independent security review, live recovery validation, production deployment and licensing.

## Conclusion

ECC now has a more coherent, testable development baseline and only one active feature branch. It is still early-development software, not production-ready or certified for sensitive production data. The next highest-value work is to integrate MFA in small slices, validate live backup/recovery operations, complete independent security review and resolve licensing.
