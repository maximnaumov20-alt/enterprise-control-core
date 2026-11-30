# Product roadmap

## Phase 0 - foundation
- [x] Public repository and initial project structure
- [x] FastAPI service and health endpoint
- [x] Basic asset CRUD API
- [x] Local PostgreSQL Docker Compose stack
- [x] Automated tests and CI workflow
- [x] Versioned database migrations

## Phase 1 - usable Community Edition
- [x] Authentication and secure password handling
- [x] Organization and user foundation
- [x] Departments and employee directory foundation
- [x] Tenant isolation and role-based access control
- [x] Tenant-scoped asset CSV import/export with validation and spreadsheet-formula protection
- [x] Tenant-scoped software licence register
- [x] Maintenance request workflow
- [x] Basic audit events
- [x] Asset inventory web interface with sign-in and role-aware controls
- [x] Administrator UI for user accounts and audit history
- [x] Authenticated password change
- [x] Per-user access-token invalidation after password or account-active-state changes
- [x] Persisted per-login sessions with individual and account-wide revocation
- [x] User interface for listing sessions, viewing timestamps and revoking individual or all sessions (PR #129)

## Phase 2 - operational readiness
- [ ] Backup and restore procedures (local encrypted backup/restore, PostgreSQL recovery CI test, S3 uploader with full read-back checksum verification, locked backup/upload orchestration and offline fake-AWS uploader tests added; real-host scheduling, live provider upload/download recovery, immutable retention and measured RPO/RTO pending)
- [ ] Structured logs and monitoring
- [x] Baseline frontend security headers and strict SPA CSP (PR #167; Swagger `/docs` is deliberately scoped separately)
- [x] Login rate limiting with shared Redis counters
- [ ] Additional API security headers and deployment hardening (API responses now set `Cache-Control: no-store` and `Pragma: no-cache`; HTTPS, secrets management, network controls and remaining deployment hardening are still pending)
- [x] Python and npm dependency vulnerability scanning in GitHub Actions (`pip-audit`, `npm audit`)
- [x] Container image vulnerability scanning for unfixed critical vulnerabilities with Trivy
- [x] Automated PostgreSQL integration coverage in Docker Compose CI (API smoke tests, tenant-backed records, and encrypted backup/restore recovery)
- [ ] Installation and upgrade documentation
- [ ] Integrate and operationally accept optional TOTP MFA with encrypted secrets, replay prevention and one-time recovery codes (implementation and automated tests are in open [PR #148](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/148); not yet in `main`; key provisioning/rotation, independent review and controlled deployment validation remain)
- [ ] Independent security review

## Licensing and release governance
- [ ] Complete third-party dependency and bundled-asset licence/provenance audit (initial audit register and release checklist added; lockfiles, release SBOM and verified notices still pending)
- [ ] Complete dependency and release SBOM governance (hashed runtime and development Python lockfiles are generated; Docker, CI and security audit consume the split locks; CI publishes provisional CycloneDX SBOM artifacts for both container images; source inventory, verified notices and release archival remain pending)
- [ ] Finalize Community licence, commercial agreement and contributor terms with qualified legal review

## Phase 3 - commercial edition
- [ ] Define and document Community/Enterprise boundaries
- [ ] Separate private commercial modules
- [ ] Licence service and offline activation design
- [ ] Enterprise integrations and reporting
- [ ] Support and subscription operations

Commercial functionality must not be represented as implemented until it exists, is tested and is documented.


## Current-main integration notes (2026-11-30)

The following changes are already in `main` and must not be tracked as pending PR work:
- Persisted session ownership/revocation regression coverage (PR #165).
- Periodic cleanup of expired in-memory login rate-limit buckets, with regression coverage (PR #166).
- Strict SPA Content Security Policy and additional browser security headers, with Docker smoke assertions (PR #167).

See [PROJECT-STATUS.md](PROJECT-STATUS.md) and [the 2026-11-30 main refresh audit](audits/2026-11-30-main-refresh.md) for the current baseline. Older full audits are historical snapshots; their commit hashes and PR inventories are not current.
