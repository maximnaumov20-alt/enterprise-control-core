# Audit note: encrypted restore and audit integrity

**Date:** 2026-11-30  
**Repository:** maximnaumov20-alt/enterprise-control-core  
**Main commit at review:** `44684edab12706c8270055b9e1a2b320f19b9ddb`

## Confirmed changes

- PR #210 requires PostgreSQL backup encryption by default and rejects plaintext backup creation unless the explicit development/test opt-out is enabled.
- PR #211 adds a CI restore drill using a synthetic marker, a temporary source database, an encrypted archive, a temporary target database and cleanup of those uniquely named databases.
- PR #212 adds tenant-scoped SHA-256 hash chaining for audit events, backfills existing rows in migration `0017_audit_event_hash_chain`, serializes PostgreSQL writers through an organization-row lock and exposes an administrator-only integrity check.
- The integrity test modifies an event payload and confirms that the endpoint reports the chain as invalid.
- PR #212 passed the seven required CI/security jobs: backend tests, frontend build, Docker/PostgreSQL smoke, shell validation, Python dependency audit, frontend dependency audit and container image vulnerability scan. CI run #837 and Security Scan #647 succeeded. The optional archive-recovery evidence job was skipped and is not required.

## Security boundary

The hash chain detects row-level tampering when the actor cannot rewrite the complete chain. It does not prevent a privileged database administrator from rebuilding the chain. Stronger independent evidence requires exporting chain-head hashes to a separately controlled append-only or immutable system. That anchoring is not implemented.

PostgreSQL row-level locking is the concurrency mechanism used by the audit writer. SQLite does not provide equivalent row-level locks; no production multi-writer guarantee for SQLite is claimed.

The restore drill validates the scripted encrypted restore path in CI with synthetic data. It does not prove live object-store retention, IAM correctness, key escrow, host scheduling, disaster recovery objectives or production durability.

## Remaining work

1. Design external immutable anchoring and key custody for audit chain heads.
2. Add a complete security-event taxonomy for login and MFA events, including unauthenticated failures, without storing secrets or tokens.
3. Validate live S3 IAM, retention/immutability, independent key escrow, scheduled backups and measured RPO/RTO.
4. Document and rehearse production MFA key provisioning, rotation and recovery.
5. Complete independent security review, deployment hardening and licensing/IP work.

## Scope and limitations

This is a repository and CI evidence update, not a penetration test, compliance assessment or production certification. No production data was used in the CI restore drill.
