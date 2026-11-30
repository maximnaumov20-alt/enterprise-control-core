# Product roadmap

> Current repository/PR inventory: [Project status](PROJECT-STATUS.md). This roadmap distinguishes code in `main` from unmerged review candidates.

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
- [x] Baseline frontend security headers
- [x] Login rate limiting with shared Redis counters
- [ ] Additional API security headers and deployment hardening (API responses now set `Cache-Control: no-store` and `Pragma: no-cache`; HTTPS, secrets management, network controls and remaining deployment hardening are still pending)
- [x] Python and npm dependency vulnerability scanning in GitHub Actions (`pip-audit`, `npm audit`)
- [x] Container image vulnerability scanning for unfixed critical vulnerabilities with Trivy
- [x] Automated PostgreSQL integration coverage in Docker Compose CI (API smoke tests, tenant-backed records, and encrypted backup/restore recovery)
- [ ] Installation and upgrade documentation
- [ ] Integrate and operationally accept optional TOTP MFA (implementation, encrypted secret storage, replay prevention, one-time recovery codes and frontend flow are proposed in [PR #148](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/148); CI, browser E2E and PostgreSQL concurrency checks passed on its recorded head, but it is not merged into `main` and still requires independent review, key provisioning/rotation and controlled deployment validation)
- [ ] Independent security review

## Pending reviewed changes (not yet part of `main`)

The following work exists in open pull requests and must not be described as released functionality until merged:
- [ ] MFA/security lifecycle: [PR #148](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/148)
- [ ] Frontend CSP and browser security headers: [PR #137](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/137)
- [ ] Session ownership regression coverage: [PR #138](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/138)
- [ ] Rate-limiter expired-bucket cleanup: [PR #153](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/153)
- [ ] S3 recovery-evidence retrieval tooling: [PR #154](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/154)
- [ ] Dependency and lockfile automation: [PR #155](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/155)
- [ ] Compatible Python dependency minimums: [PR #157](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/157)
- [ ] Frontend/toolchain upgrade: [PR #160](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/160)
- [ ] Automated AI PR reviewer: [PR #161](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/161) (Draft; workflow activation not yet verified)
- [ ] Repository governance, audit and project-status documentation: [PR #136](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/136) (includes the documentation previously stacked in PR #143)

These PRs are review candidates, not completed roadmap items. Passing CI does not equal merge, release, independent security approval or production acceptance.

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
