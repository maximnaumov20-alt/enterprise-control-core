# ECC: main-branch audit refresh

- **Date:** 2026-11-30
- **Repository:** `maximnaumov20-alt/enterprise-control-core`
- **Reviewed main commit:** `63f2506ee9b8005d06a681dccb75d860c334efbe`
- **Scope:** current-main change reconciliation, CI/security workflow results, repository ruleset and open PR inventory.
- **Limitations:** focused refresh, not a new line-by-line penetration test or independent security assessment. No production data, secrets or customer systems were accessed.

## Executive summary

Three changes have landed on `main`:

1. **PR #165:** session ownership and cross-user revocation regression tests.
2. **PR #166:** bounded periodic cleanup of expired in-memory login rate-limit buckets, under the existing lock, with deterministic regression coverage. Redis behavior is unchanged.
3. **PR #167:** strict SPA Content Security Policy without `unsafe-inline` or the third-party CDN, baseline browser security headers, and Docker smoke assertions keeping the SPA-only CSP off Swagger `/docs`.

PR #167 merged as `63f2506ee9b8005d06a681dccb75d860c334efbe`. Exact-head workflows passed:
- [ECC CI #46366524013](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46366524013) — backend/API tests, frontend build, Docker builds, PostgreSQL Compose smoke test, migrations and shell validation.
- [Security Scan #46366523978](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46366523978) — Python/frontend dependency audits, container scans and SBOM generation.

PR #166 exact-head checks also passed: [ECC CI #46366183402](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46366183402), [Security Scan #46366183394](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46366183394). Passing automation is not proof of production readiness.

## Main protection

The active ruleset **Protect main** (ID `28054326`) targets `refs/heads/main`. Its recorded configuration requires a PR, zero approving reviews for the single-maintainer workflow, dismissal of stale approvals, resolution of review threads, seven strict required checks, and blocks deletion and force-push. No bypass actors are configured.

Required checks: `test`, `frontend-build`, `docker-build`, `shell-validation`, `Python dependency audit`, `Frontend dependency audit`, `Container image vulnerability scan`. Browser E2E and MFA PostgreSQL concurrency are additional workflows, not required checks.

## Confirmed progress

### Authentication and sessions
Persisted sessions and revocation are in main. PR #165 covers retrieving only one's own sessions and preventing cross-user session revocation. PR #166's periodic expired-bucket cleanup is in main; Redis counters are unchanged.

### Frontend security
PR #167 removes permissive inline-script/style and third-party CDN allowances from the SPA CSP. Baseline headers include content-type sniffing protection, referrer policy, frame protection, permitted-cross-domain policy, DNS-prefetch control, same-origin resource policy and restrictive Permissions Policy. The strict CSP is scoped to the SPA route. Swagger `/docs` intentionally does not inherit it; restrict docs at the public reverse proxy or disable them where unnecessary. CI asserts the SPA headers and confirms the SPA-only CSP is absent from `/docs`.

### Backup and recovery
CI exercises backup/restore code and PostgreSQL Compose smoke scenarios. S3 evidence retrieval remains in PR #154. Real cloud IAM behavior, off-host retention/durability, independent key escrow, live provider retrieval and measured RPO/RTO remain unverified.

## Open integration queue

- **#148 MFA/auth hardening:** large stacked branch (143 commits at last inspection). Prior CI, Security Scan, browser E2E and PostgreSQL concurrency passed on its recorded head, but this does not justify wholesale merge. Re-review and isolate small current-main changes. Key provisioning/rotation/recovery and controlled deployment remain unverified.
- **#154 S3 recovery evidence:** fake-AWS tests exist; live AWS IAM and durability are unverified.
- **#155 Actions/lock verification:** review workflow permissions and pinned tooling.
- **#157 Python dependency minima:** verify constraints against current lockfiles and audit results.
- **#160 frontend stack:** React 19/Vite 8/Node 26/Nginx; require compatibility review and fresh checks.
- **#136 documentation:** stale stacked branch; this refresh is the current-main replacement. Do not merge the old branch wholesale.

## Risks and unverified areas

1. No independent security review or penetration test. ChatGPT-assisted review is not an independent external assessment.
2. MFA is not integrated into main. Do not claim it as a released capability.
3. Recovery is not operationally proven. CI/fake-AWS tests do not establish off-host restore capability or measured recovery objectives.
4. Licensing/IP remains unresolved: no final software licence or legally reviewed commercial terms; third-party notices and provenance need completion.
5. Production deployment is unverified: TLS, secrets management, network policy, monitoring, alerting, backup scheduling and incident procedures need environment-specific validation.
6. Swagger `/docs` needs access restriction at the public edge or disabling if unnecessary.
7. Dependency and frontend-stack PRs remain pending; old green checks do not prove integration with current main.

## Readiness estimate

**Estimated commercial-MVP readiness: 48–52% (working estimate, midpoint 50%).** Qualitative engineering estimate, not a measured metric, valuation or security guarantee. It reflects integrated session-isolation tests, rate-limiter fallback cleanup and stricter frontend browser policy. The estimate remains limited by absent independent security review, operational recovery evidence, MFA integration, legal licensing and production validation.

## Conclusion

ECC has a functional development foundation and improving CI/security controls. It is not production-ready and must not be represented as certified or safe for sensitive production data. Priorities are small safe PR reconciliation, MFA integration, real backup restoration validation, licensing and deployment readiness.
