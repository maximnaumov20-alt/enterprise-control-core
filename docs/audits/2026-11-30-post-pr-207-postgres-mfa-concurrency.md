# Post-PR #207 PostgreSQL MFA concurrency validation

**Date:** 2026-11-30  
**Repository:** maximnaumov20-alt/enterprise-control-core  
**Merged commit:** `70c61a6c52e142b093a24a76c1e9d43bdbeadfc0`  
**PR:** [#207](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/207)

## Scope

PR #207 adds a PostgreSQL-only concurrency regression script and runs it inside the existing disposable PostgreSQL Docker Compose smoke test. The tests create uniquely scoped temporary tenant/user/MFA records and remove only those records in a `finally` cleanup. No production data or credentials are used.

The regression covers four competing-transaction cases:

1. Two transactions attempt to consume the same TOTP counter; exactly one must succeed.
2. Two transactions attempt to consume the same login challenge; exactly one must succeed.
3. Two transactions attempt to consume the same recovery code; exactly one must succeed.
4. Two transactions replace recovery-code batches concurrently; row locking must leave exactly one current batch valid.

## Verified CI evidence

The tested PR head was `94366b975befa51c99500ae97ce737f88cc9dd65`.

- [ECC CI run #815](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46409340707): success.
- [ECC Security Scan run #625](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46409340765): success.
- All seven required checks completed successfully.
- The PostgreSQL Compose smoke test, including the new MFA concurrency script, completed successfully.
- The optional `archive-recovery-evidence` job was skipped; it is not a required check.

PR #207 was squash-merged into `main` as `70c61a6c52e142b093a24a76c1e9d43bdbeadfc0`.

## What this proves

The CI PostgreSQL environment exercised the targeted atomicity and locking paths with concurrent transactions. This closes the specific PostgreSQL concurrency-validation gap identified in the previous status note.

## What this does not prove

This is not a full end-to-end security assessment or production certification. Remaining work includes:

- End-to-end API tests for the complete MFA login/enrollment/recovery journey on PostgreSQL.
- Verification of enabled/disabled account behavior, challenge expiry and attempt limits, account throttling, tenant isolation, and no session issuance before successful second-factor verification.
- Production key provisioning, rotation and recovery procedures.
- Independent security review and deployment hardening.

## Conclusion

The four targeted PostgreSQL concurrency scenarios passed in CI. MFA persistence concurrency is now covered by an automated regression test, while complete lifecycle validation and operational security controls remain release gates.
