# ECC project status

**Updated:** 2026-12-01  
**Repository:** maximnaumov20-alt/enterprise-control-core  
**Current main:** `cdaeeb6b86b929e4cfdb0a259840a3a4e430dbab` (PR #216)  
**Latest status note:** [Full technical audit, 2026-12-01](audits/2026-12-01-full-audit.md)

## Verified repository baseline

- PR #212 is merged. Its tenant-scoped SHA-256 audit hash-chain implementation and migration are in `main`.
- PR #211 added a real PostgreSQL encrypted backup/restore drill using isolated temporary databases and synthetic data; it passed CI before merge.
- PR #207 added PostgreSQL concurrency regressions for TOTP replay-counter consumption, login-challenge consumption, recovery-code consumption and concurrent recovery-code replacement.
- MFA enrollment, second-factor login, recovery-code lifecycle, account-scoped throttling, session invalidation and frontend controls are implemented. PostgreSQL MFA API end-to-end coverage was added in PR #209.
- PR #148's archival branch remains intentionally preserved because it contains useful legacy work and a conflicting migration. Do not merge it wholesale.
- Some merged source branches remain in the remote branch inventory. The available GitHub connector does not expose a branch-delete operation; no claim of cleanup is made.
- The seven required CI/security checks are: `test`, `frontend-build`, `docker-build`, `shell-validation`, `Python dependency audit`, `Frontend dependency audit`, and `Container image vulnerability scan`.

## Recent security and operational work

- **PRs #192–#195:** encrypted TOTP secret storage, RFC 6238 primitives, tenant-scoped credentials and atomic replay-counter consumption.
- **PRs #197–#205:** login challenges, recovery-code lifecycle, account-level MFA throttling, MFA enrollment/login API and frontend controls.
- **PR #207:** PostgreSQL concurrency regression tests.
- **PR #209:** PostgreSQL-backed MFA login API end-to-end scenarios, including no session before second-factor success, tenant isolation, replay rejection, recovery-code one-time use and account throttling.
- **PR #210:** PostgreSQL backup encryption is required by default; plaintext opt-out is restricted to explicit synthetic development/test use.
- **PR #211:** encrypted PostgreSQL backup/restore drill in CI, using isolated temporary source/target databases.
- **PR #212:** tenant-scoped SHA-256 audit hash chains, historical-event backfill, serialized PostgreSQL writers and an administrator-only integrity verification endpoint.

## Changes after PR #212

- **PR #213:** documentation follow-up for audit integrity and backup/restore.
- **PR #214:** audit events for password authentication.
- **PR #215:** audit events for user role changes, deactivation and reactivation.
- **PR #216:** persisted revocation of active authentication sessions on password change and user deactivation.
- **PR #222:** open test-only PR for MFA audit-write rollback; not included in main.
- **PR #223:** open audit/security PR containing the 2026-12-01 full audit, documentation corrections and password-login throttling hardening; not included in main until merged.

## Audit integrity status

Audit events are chained independently per organization. Each event hash covers the normalized timestamp, actor, action, entity reference, details and previous event hash. Existing rows are backfilled by migration `0017_audit_event_hash_chain`. The integrity endpoint reports the first invalid event in the authenticated administrator's tenant.

This is tamper-evident, not tamper-proof. A database owner or attacker with sufficient write privileges can rewrite the complete chain. Independent immutable anchoring of chain-head hashes is still required for stronger evidence. SQLite does not provide PostgreSQL-style row-level locking; concurrent multi-writer production use must be validated on the selected database engine.

## Remaining release risks

- External immutable audit anchoring and controlled retention are not implemented.
- Audit event taxonomy is incomplete, especially unauthenticated authentication failures and MFA challenge events. Never log passwords, TOTP secrets, tokens or recovery codes.
- Live S3 IAM/retention, immutable off-host backup storage, independent key escrow, scheduled real-host operations and measured RPO/RTO are not confirmed. CI restore drills do not certify a production deployment.
- Production key provisioning, rotation and recovery procedures need an operational runbook and rehearsal.
- HTTPS edge configuration, secrets management, network policy, monitoring, alerting and incident procedures need environment-specific validation.
- No independent penetration test or external security assessment is confirmed.
- `backend/app/main.py` remains large; split incrementally with behavior-preserving tests.
- Final software licence/IP terms and verified third-party notices/provenance remain unfinished.

## CI evidence

PR #216 head `38522c6df8710fbd3a05a8f5ea9087d3ec1322e6` passed required CI and security checks before merge. PR #212's historical evidence remains in its merge record. [ECC CI run #837](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46413771817) and [ECC Security Scan #647](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46413771830) completed successfully. The optional `archive-recovery-evidence` job was skipped and is not required. PR #212 was squash-merged as `44684edab12706c8270055b9e1a2b320f19b9ddb`.

## Readiness

No numeric readiness percentage is assigned here. MFA has meaningful PostgreSQL API and concurrency regression coverage, backup encryption defaults are hardened, and an encrypted restore drill runs in CI. External audit anchoring, operational backup acceptance, deployment hardening, independent security review and licensing remain release gates. ECC is not production-ready.

## Branch hygiene

The PR #148 archive branch is intentionally retained for selective extraction only. Merged source branches may remain remotely because the available GitHub connector does not expose a branch-delete operation. Do not delete the archive or any branch without exact-SHA, open-PR and dependency checks.
