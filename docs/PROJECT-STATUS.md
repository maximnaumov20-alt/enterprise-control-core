# ECC project status

**Updated:** 2026-11-30  
**Repository:** maximnaumov20-alt/enterprise-control-core  
**Current main:** `70c61a6c52e142b093a24a76c1e9d43bdbeadfc0` (PR #207)  
**Latest status note:** [PostgreSQL MFA concurrency validation](audits/2026-11-30-post-pr-207-postgres-mfa-concurrency.md)

## Verified repository baseline

- Default branch is `main`; the recorded main SHA is the squash merge of PR #207 (`70c61a6c52e142b093a24a76c1e9d43bdbeadfc0`).
- No open pull requests were returned by the repository's recent-PR query at this refresh. Verify GitHub before relying on this snapshot.
- Branch inventory after PR #207 included `main`, the preserved `audit/2026-11-27-followup` archive for closed PR #148, and the merged source branch `test/mfa-postgres-concurrency`. The archive contains potentially useful legacy work and a migration that conflicts with the current migration chain; do not merge it wholesale. The merged test branch is no longer active work; the available GitHub connector does not expose a branch-delete operation, so it remains pending safe cleanup.
- Main protection was previously verified with PR-required flow, seven required checks, force-push/deletion restrictions and no bypass actors. Re-read the live ruleset before relying on that configuration.
- Required checks previously identified: `test`, `frontend-build`, `docker-build`, `shell-validation`, `Python dependency audit`, `Frontend dependency audit`, and `Container image vulnerability scan`.

## Recent merged work

- **PRs #192–#195:** AES-256-GCM TOTP-secret encryption with tenant-bound associated data, RFC 6238 TOTP primitives, tenant-scoped credential schema and atomic replay-counter consumption.
- **PR #197:** tenant-scoped login challenge and recovery-code schema, atomic challenge/recovery operations and bounded challenge lockout behavior.
- **PR #198:** recovery-code generation, normalization, Argon2 hashing and verification primitives.
- **PR #199:** status/security documentation refresh.
- **PR #200:** tenant-scoped recovery-code issuance; only hashes are persisted and plaintext is returned once.
- **PR #201:** recovery-code verification and atomic one-time consumption.
- **PR #202:** account-scoped MFA throttling with Redis atomic counters and fail-closed shared-store behavior.
- **PR #203:** MFA second-factor login integration; a session is not issued before successful second-factor verification.
- **PR #204:** enrollment, confirmation, disablement and recovery-code regeneration API lifecycle, reauthentication and session revocation.
- **PR #205:** frontend MFA security settings and recovery-code controls.
- **PR #207:** PostgreSQL concurrency regression coverage for TOTP replay-counter consumption, login-challenge consumption, recovery-code consumption and concurrent recovery-code replacement.

## MFA status

The main implementation now includes the enrollment and login lifecycle, encrypted TOTP secret storage, atomic replay protection, tenant-scoped challenges, account-level throttling, recovery-code issuance and one-time consumption, session invalidation on sensitive MFA changes, and frontend controls.

This is implementation status, not production certification. The following validation remains necessary:

1. Expand full MFA end-to-end API integration tests against PostgreSQL for enabled/disabled users, challenge expiry/attempt limits, account throttling, recovery path, tenant isolation and the invariant that no session is issued before second-factor success.
2. PostgreSQL concurrency smoke coverage now passes in CI for atomic TOTP replay-counter consumption, login-challenge consumption, recovery-code consumption and concurrent recovery-code replacement using row locking.
3. Verify production key provisioning, rotation, backup and recovery procedures.

## Remaining project risks

- **Backups:** live S3 IAM/retention, immutable off-host copies, independent key escrow, restore drill and measured RPO/RTO are not confirmed. The backup script's optional encryption behavior needs production-hardening so an unencrypted backup cannot be mistaken for an acceptable production artifact.
- **Audit maturity:** basic audit records exist, but storage is not tamper-evident and the security-event taxonomy is incomplete. Authentication failures without an authenticated actor need a safe system-event pattern; never record secrets, tokens or recovery codes.
- **Deployment:** TLS termination, secrets management, network policy, monitoring, alerting, scheduling and incident procedures need environment-specific validation.
- **Independent review:** no independent penetration test or external security assessment is confirmed.
- **Architecture:** `backend/app/main.py` remains large and should be split incrementally with behavior-preserving tests.
- **Licensing/IP:** no final software licence or legally reviewed commercial terms are published; third-party notices and provenance remain unfinished.

## CI evidence

PR #207 head `94366b975befa51c99500ae97ce737f88cc9dd65` passed all seven required checks before merge. ECC CI run [#815](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46409340707) and ECC Security Scan run [#625](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46409340765) both completed successfully. The PostgreSQL Compose smoke test, including all four MFA concurrency scenarios, passed. Optional `archive-recovery-evidence` was skipped and is not required. PR #207 was squash-merged as `70c61a6c52e142b093a24a76c1e9d43bdbeadfc0`.

## Readiness

No new numeric readiness percentage is assigned in this documentation-only refresh. Targeted PostgreSQL MFA concurrency validation now passes in CI; full MFA end-to-end validation, backup/restore acceptance, tamper-evident audit storage, independent security review, licensing and deployment hardening remain material release gates. ECC is not production-ready.

## Branch hygiene

The PR #148 archive branch is intentionally retained for selective extraction only. The merged PR #207 source branch remains in the remote branch inventory because the available GitHub connector does not expose a branch-delete operation. Do not delete the archive or any branch without exact-SHA, open-PR and dependency checks.
