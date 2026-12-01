# Product roadmap

## Phase 0 - foundation
- [x] FastAPI service, PostgreSQL stack, versioned migrations and automated CI
- [x] Authentication, organization model, tenant isolation and role-based access control
- [x] Asset inventory, software licence register, maintenance workflow and web UI
- [x] Basic administrator audit history and session revocation

## Phase 1 - security foundation
- [x] MFA TOTP primitives and encrypted tenant-scoped secret storage (PRs #192–#194)
- [x] Atomic TOTP replay prevention and tenant-scoped MFA challenge/recovery storage (PRs #195, #197)
- [x] Recovery-code generation, Argon2 hashing, issuance and one-time consumption (PRs #198, #200, #201)
- [x] Account-scoped MFA throttling (PR #202)
- [x] MFA login, enrollment, confirmation, disablement, recovery lifecycle and session invalidation (PRs #203–#205)
- [x] Frontend MFA security controls (PR #205)
- [x] PostgreSQL concurrency tests for TOTP, challenge, recovery-code consumption and concurrent recovery-code replacement (PR #207)
- [x] PostgreSQL MFA login API end-to-end regression scenarios (PR #209)

## Phase 2 - operational readiness
- [x] PostgreSQL backup encryption required by default; explicit plaintext opt-out limited to synthetic development/test use (PR #210)
- [x] Real PostgreSQL encrypted backup/restore drill in CI with isolated temporary databases (PR #211)
- [ ] Production backup operations: live S3 IAM, immutable retention, independent key escrow, scheduled host execution, restore rehearsal and measured RPO/RTO
- [ ] Structured security-event taxonomy, including unauthenticated login failures and MFA challenge issue/failure/success/recovery events
- [x] Tenant-scoped SHA-256 audit event hash chain, historical backfill and administrator integrity verification (PR #212)
- [ ] Independent immutable anchoring of audit chain-head hashes and controlled retention
- [ ] HTTPS, secrets management, restrictive network policy, monitoring, alerting and incident procedures
- [ ] Incremental extraction of modules from `backend/app/main.py`
- [ ] Installation and upgrade documentation
- [ ] Define HIGH/CRITICAL and unfixed vulnerability handling; maintain scheduled digest updates and image provenance review
- [ ] Pin and hash-lock CI security scanner tooling (including pip-audit) and record tool versions
- [ ] Make API image OS-package updates reproducible through a controlled Debian snapshot or reviewed refreshed base digest
- [ ] Optional external penetration test / security assessment when resources are available; record scope and findings. The project uses documented maintainer self-review and exact-head CI as its single-maintainer controls; no independent approval is expected.

## Licensing and release governance
- [ ] Complete third-party dependency and bundled-asset licence/provenance audit
- [ ] Verify and archive release SBOMs and notices
- [ ] Finalize Community licence, commercial agreement and contributor terms with qualified legal review

## Phase 3 - commercial edition
- [ ] Define documented Community/Enterprise boundaries
- [ ] Implement private commercial modules, licensing/activation and enterprise integrations
- [ ] Establish support and subscription operations

Commercial functionality must not be represented as implemented until it exists, is tested and documented.

## Current-main integration notes (2026-12-01)

- PR #207 added PostgreSQL concurrency regression coverage for MFA persistence.
- PR #209 added PostgreSQL-backed MFA login API end-to-end tests.
- PR #210 hardened PostgreSQL backup encryption defaults.
- PR #211 added a real encrypted PostgreSQL backup/restore CI drill.
- PR #212 added tenant-scoped SHA-256 audit hash chaining and integrity verification.
- PR #213 documented the audit-chain and encrypted restore behavior.
- PR #214 added password-authentication audit events.
- PR #215 added user role and activation audit events.
- PR #216 persisted active-session revocation on password change and user deactivation.

PRs #222 and #223 are open and are not part of `main`. PR #223 pins third-party GitHub Actions and all Dockerfile, Compose, Trivy and Syft image references to immutable SHAs/digests on its branch. Vulnerability-threshold policy and scheduled provenance review remain open. See [PROJECT-STATUS.md](PROJECT-STATUS.md) and [the 2026-12-01 full audit](audits/2026-12-01-full-audit.md) for the verified baseline and remaining limitations.
