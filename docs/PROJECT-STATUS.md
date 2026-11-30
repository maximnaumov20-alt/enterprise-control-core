# ECC project status

**Updated:** 2026-11-30  
**Repository:** maximnaumov20-alt/enterprise-control-core  
**Current main at this documentation refresh:** `070a537c81847c9cba9d1bc3c08b86c34dc1b703` (PR #198)  
**Latest focused audit:** [Post-PR #198 status refresh](audits/2026-11-30-post-pr-198-status-refresh.md)

## Verified repository baseline

- Default branch is `main`; latest verified commit is `070a537c81847c9cba9d1bc3c08b86c34dc1b703` (squash merge of PR #198).
- Open pull requests: **0 at the time of this refresh**; verify GitHub before relying on this snapshot.
- Branch inventory before cleanup: `main`, `security/mfa-recovery-code-verifier` (merged PR #198), and `audit/2026-11-27-followup` (preserved archive). The latter is a preserved archive for closed PR #148, not an active development branch. It is intentionally retained because it contains potentially useful legacy work that must be selectively reviewed before any deletion.
- Main protection ruleset **Protect main** (ID 28054326) was previously verified: PR required, zero approving reviews for the single-maintainer workflow, stale approvals dismissed, review threads resolved, seven required checks, force-push and branch deletion blocked, no bypass actors.
- Required checks: `test`, `frontend-build`, `docker-build`, `shell-validation`, `Python dependency audit`, `Frontend dependency audit`, and `Container image vulnerability scan`.
- PR #195 was merged after its seven required checks passed. Merge commit: [99f74a8](https://github.com/maximnaumov20-alt/enterprise-control-core/commit/99f74a8077c9c17512ba4108da46c7a05f5ffa1c).
- **PR #198:** recovery-code generation, normalization, Argon2 hashing and verification primitives were merged after all seven required checks passed on head `2143fdeab63695f46da31de6503bf8ac1bb27544`. Merge commit: [070a537](https://github.com/maximnaumov20-alt/enterprise-control-core/commit/070a537c81847c9cba9d1bc3c08b86c34dc1b703). CI run [#792](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46394763038); Security Scan [#602](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46394763028). The optional `archive-recovery-evidence` job was skipped, not required.

## Recent security foundation merged to main

- **PR #192:** isolated AES-256-GCM encryption helper for TOTP secrets, with organization/user identity bound as AEAD associated data, versioned envelopes and active/previous keyring support.
- **PR #193:** RFC 6238 TOTP/HOTP primitives, bounded verification window, secret generation and provisioning URI helper.
- **PR #194:** tenant-scoped `mfa_credentials` schema, composite organization/user key and foreign key, enrollment-state constraints and replay counter.
- **PR #195:** atomic pending-credential confirmation and monotonic TOTP counter consumption to reject replay.
- Migration `0014_mfa_credentials` is the current migration after `0013_auth_sessions`. Do not reintroduce the conflicting legacy `0014_mfa_lifecycle` migration from archived PR #148.

These are security building blocks, **not a complete or enabled MFA user journey**. MFA enrollment endpoints, login challenge integration, recovery-code issuance/persistence/one-time consumption, user-facing UI, operational key provisioning/rotation and controlled rollout are still outstanding. PR #198 supplies only isolated generation/hash/verification primitives. Do not claim that MFA is fully available to users.

## Main product capabilities

- FastAPI backend and React 19 / TypeScript 7 / Vite 8.4 frontend served by Nginx.
- PostgreSQL, SQLAlchemy and Alembic migrations.
- Authentication, admin/editor/viewer authorization and tenant-scoped business APIs.
- Assets, software licences, employees, departments and maintenance requests.
- Persisted login sessions, mandatory JWT session binding, per-session and account-wide revocation.
- Redis-backed login rate limiting and cleanup of expired in-memory fallback buckets.
- Basic audit events and strict SPA CSP/browser security headers.
- Docker Compose, CI, dependency/container security scans, CycloneDX SBOM generation, backup/restore tooling and S3 recovery-evidence retrieval.
- MFA cryptographic, schema and atomic replay-prevention foundation described above.

## Remaining work and verified limitations

1. **Complete MFA flow:** enrollment lifecycle, login challenge, recovery codes, rate limits, key provisioning/rotation and end-to-end tests.
2. **Recovery operations:** CI and fake-AWS tests do not prove live S3 IAM, off-host retention/durability, immutable backups, independent key escrow, a real restore drill or measured RPO/RTO.
3. **Independent security review:** no external penetration test or independent assessment has been completed.
4. **Production deployment:** TLS termination, secrets management, network policy, monitoring, alerting, backup scheduling and incident procedures need environment-specific validation.
5. **Licensing/IP:** no final software licence or legally reviewed commercial terms have been published; third-party notices and provenance need completion.
6. **Audit maturity:** basic audit events exist, but tamper-evident storage and a complete event taxonomy remain future work.
7. **Documentation accuracy:** this refresh corrects stale statements that still described PR #148 as open and all MFA work as absent from main.

## Readiness

The previous **55%** commercial-MVP estimate is not being carried forward as a fresh measurement. The MFA foundation is a meaningful increment, but the complete workflow and operational acceptance remain incomplete. A defensible updated percentage requires a broader current-main review and explicit weighted acceptance criteria; no valuation is inferred from this status page.

## Branch hygiene

The exact-SHA cleanup workflow is intended to remove merged and explicitly superseded branches only when PR provenance, expected branch head and replacement/main evidence match. It preserves open PR heads and changed refs. PR #198 is merged. Its source branch may be deleted only after checking the exact remote head and confirming no open PR or other references depend on it. The remaining legacy archive branch for PR #148 must not be merged wholesale or deleted before its useful changes have been reviewed and safely extracted.
