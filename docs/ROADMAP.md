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
- [x] Mandatory JWT binding to an unexpired, unrevoked persisted session; legacy tokens without a session ID are rejected (PR #187)
- [x] User interface for listing sessions, viewing timestamps and revoking individual or all sessions (PR #129)

## Phase 2 - operational readiness
- [ ] Backup and restore procedures (local encrypted backup/restore, PostgreSQL recovery CI test, S3 uploader with read-back checksum verification, locked backup/upload orchestration, offline fake-AWS tests and a separate S3 recovery-evidence downloader with metadata/SHA-256 validation and atomic no-overwrite publication are implemented; live provider IAM, real-host scheduling, immutable retention, independent restore drill and measured RPO/RTO remain pending)
- [ ] Structured logs and monitoring
- [x] Baseline frontend security headers and strict SPA CSP (PR #167; Swagger `/docs` is deliberately scoped separately)
- [x] Modernize frontend stack to React 19, Vite 8.4, TypeScript 7 and Node 26 with locked npm ci builds (PRs #174 and #188)
- [x] Login rate limiting with shared Redis counters
- [ ] Additional API security headers and deployment hardening (API responses now set `Cache-Control: no-store` and `Pragma: no-cache`; HTTPS, secrets management, network controls and remaining deployment hardening are still pending)
- [x] Python and npm dependency vulnerability scanning in GitHub Actions (`pip-audit`, `npm audit`)
- [x] Deterministic hash-pinned Python lock verification and refreshed dependency minimums (PRs #170, #173 and #188)
- [x] Exact-SHA safe branch cleanup for merged and superseded refs (PRs #184, #186, #188 and #189)
- [x] Container image vulnerability scanning for unfixed critical vulnerabilities with Trivy
- [x] Automated PostgreSQL integration coverage in Docker Compose CI (API smoke tests, tenant-backed records, and encrypted backup/restore recovery)
- [ ] Installation and upgrade documentation
- [x] Add isolated TOTP primitives, encrypted per-user secret storage, tenant-scoped MFA credential schema and atomic replay-counter persistence (PRs #192–#195; automated unit/schema tests are in `main`)
- [x] Implement MFA enrollment, login challenge, TOTP/recovery-code verification, one-time recovery-code issuance/consumption, account-scoped throttling, session revocation and frontend security controls (PRs #197–#205)
- [ ] Validate the complete MFA journey against PostgreSQL, including challenge expiry and throttling behavior; targeted concurrency/locking regressions for TOTP replay, login challenge consumption, recovery-code consumption and concurrent recovery-code replacement passed in CI (PR #207). Complete operational key provisioning/rotation, independent review and controlled rollout.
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


## Current-main integration notes (2026-11-30, post-integration refresh)

The following changes are already in `main` and must not be tracked as pending PR work:
- Persisted session ownership/revocation regression coverage (PR #165) and mandatory session-bound access tokens (PR #187).
- Periodic cleanup of expired in-memory login rate-limit buckets (PR #166).
- Strict SPA Content Security Policy and browser security headers with Docker smoke assertions (PR #167).
- S3 recovery-evidence downloader with offline fake-AWS regression coverage (PR #183).
- React 19/Vite 8.4 frontend, refreshed Python dependencies and deterministic lock verification (PRs #174 and #188).
- Repository branch cleanup with exact-SHA and PR-provenance checks; the prior cleanup snapshot contained `main` plus the preserved archive branch for closed PR #148. The PR #207 source branch remained after merge and still needs safe remote cleanup.

See [PROJECT-STATUS.md](PROJECT-STATUS.md) and [the post-integration audit](audits/2026-11-30-post-integration-refresh.md) for the verified baseline. Older full audits are historical snapshots; their commit hashes and PR inventories are not current.




## Current-main integration notes (2026-11-30, PRs #199–#207)

- PR #199 corrected status/security documentation after recovery primitives were merged.
- PR #200 added tenant-scoped recovery-code issuance: Argon2 hashes are persisted, plaintext codes are returned once, and replacement is serialized with row locking.
- PR #201 added tenant-scoped verification and atomic one-time consumption of recovery codes.
- PR #202 added account-scoped MFA rate limiting with atomic Redis counters and fail-closed behavior when a shared store is required but unavailable.
- PR #203 integrated the MFA second-factor login challenge; access sessions are issued only after successful second-factor verification.
- PR #204 added enrollment, confirmation, disablement and recovery-code regeneration endpoints, reauthentication requirements and session revocation.
- PR #205 added MFA security controls to the frontend, including one-time recovery-code display.
- PR #207 added PostgreSQL concurrency regression tests for TOTP counter consumption, login-challenge consumption, recovery-code consumption and concurrent recovery-code replacement. All seven required checks passed, including the PostgreSQL Compose smoke test.
- PR #207 was squash-merged at `70c61a6c52e142b093a24a76c1e9d43bdbeadfc0`; CI run #815 and Security Scan #625 both succeeded.

The archive branch for PR #148 remains intentionally preserved because it contains useful legacy work and a conflicting migration. Do not merge it wholesale.
