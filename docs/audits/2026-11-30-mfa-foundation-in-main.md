# ECC focused audit: MFA foundation and repository status

- **Date:** 2026-11-30
- **Repository:** maximnaumov20-alt/enterprise-control-core
- **Reviewed base:** `99f74a8077c9c17512ba4108da46c7a05f5ffa1c`
- **Scope:** current MFA implementation slices merged by PRs #192–#195, migration sequence, branch/PR inventory and project-facing status documentation.
- **Limitations:** focused source and repository-state review. This is not a full line-by-line application audit, penetration test, PostgreSQL production concurrency test or independent security assessment. No production data or secrets were accessed.

## Executive summary

The repository's public-facing documentation had fallen behind the actual main branch. README and roadmap still described PR #148 as open and all MFA work as absent from main, while PR #148 had been closed and four smaller MFA foundation PRs had been merged. The status page also referenced an older main SHA and stale branch/PR counts.

This documentation refresh corrects those statements and records the actual boundary: cryptographic TOTP primitives, encrypted secret storage, tenant-scoped credential schema and atomic replay-counter persistence are in main, but the complete enrollment/login/recovery experience is not.

## Confirmed integrations

- **PR #192:** AES-256-GCM encryption helper; organization/user identity is included in AEAD associated data; versioned envelope; active and previous key support.
- **PR #193:** RFC 6238 TOTP/HOTP primitives, secret generation, bounded verification window and provisioning URI helper.
- **PR #194:** `mfa_credentials` table with composite tenant/user identity, same-tenant foreign key, enrollment-state constraints and last-used counter.
- **PR #195:** conditional atomic update for pending enrollment confirmation and strictly increasing TOTP counter consumption to reject replay.

## Migration integrity observation

The current migration chain contains `0014_mfa_credentials`, following `0013_auth_sessions`. The archived PR #148 contains an older, conflicting migration also numbered 0014. It must not be merged wholesale or have its migration copied unchanged. Any future schema work must continue from the current main migration head with a new revision identifier.

## Current repository inventory

- Open pull requests: **0**.
- Branches: **2** (`main` and `audit/2026-11-27-followup`).
- The non-main branch is retained as an archive for closed PR #148 because it may contain useful code not yet extracted. It is not an active PR and is not merge-ready.
- PR #195 was merged at commit `99f74a8077c9c17512ba4108da46c7a05f5ffa1c` after its seven required checks passed on the final head SHA.

## Confirmed limitations and risks

1. MFA is not yet a complete end-user feature. Enrollment endpoints, login challenge integration, one-time recovery codes, user-facing UI and complete end-to-end flows remain outstanding.
2. Encryption key configuration and rotation need deployment documentation, secret-manager integration and controlled operational validation before enabling MFA for real users.
3. Unit/schema tests do not replace PostgreSQL concurrency testing of replay protection under the production database isolation and transaction model.
4. No independent security review or penetration test has been completed.
5. Live S3 IAM, off-host retention, independent key escrow, restore drills and measured RPO/RTO remain unverified.
6. Production TLS, secrets management, network policy, monitoring and incident procedures remain deployment-specific work.
7. Final software licensing, third-party notices and IP provenance remain unresolved.

## Documentation corrections in this change

- README now distinguishes the merged MFA foundation from the unfinished full MFA flow.
- Roadmap marks PRs #192–#195 as completed foundation work and tracks enrollment/login/recovery separately.
- Project status now records the current main SHA, zero open PRs and two branches, including the preserved closed-PR archive.
- No application runtime code, database schema or security policy is changed by this documentation-only PR.

## Conclusion

The MFA foundation is materially further along than the previous status pages stated. The next implementation step should be a small, separately tested enrollment lifecycle slice based on the current main schema and encryption helpers. Do not enable MFA globally until enrollment, login challenge, recovery, rate limiting, key operations and PostgreSQL concurrency behavior are covered and reviewed.
