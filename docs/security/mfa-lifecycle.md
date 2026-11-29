# MFA lifecycle API and operational notes

This document describes the MFA implementation in the current pull-request stack. The implementation is not yet merged into `main` and must not be treated as production-approved solely because automated checks pass.

## Enrollment

1. An authenticated user calls `POST /api/v1/auth/mfa/enrollment`.
2. The API creates or renews a pending factor with a ten-minute expiry and returns the TOTP secret and provisioning URI to the authenticated caller.
3. The user confirms with `POST /api/v1/auth/mfa/enrollment/confirm`.
4. Only a valid six-digit TOTP code activates the factor. The accepted counter is stored immediately so that the enrollment code cannot be reused for login.
5. Ten recovery codes are returned once. Only password hashes are stored; generated codes contain 128 bits of randomness.

## Login

1. Password login remains rate-limited.
2. If no enabled factor exists, the existing bearer-token flow is preserved.
3. If MFA is enabled, password login creates a five-minute, one-use challenge and does not issue an access token.
4. `POST /api/v1/auth/mfa/challenge/verify` accepts either a fresh TOTP code or an unused recovery code.
5. A successful challenge creates the authenticated session and access token. Challenge attempts are capped and rate-limited.

## Replay protection and tenant isolation

- TOTP acceptance uses a conditional database update requiring the accepted counter to be greater than the last stored counter. This is the replay and concurrent-use guard.
- Factor, challenge and recovery-code rows carry organization and user identifiers and use composite foreign keys to the same-organization user key.
- Challenge tokens are stored only as SHA-256 digests.
- Recovery codes are stored only as password hashes and consumed with a conditional update.
- TOTP secrets are encrypted with AES-256-GCM. The authenticated additional data binds ciphertext to its organization and user; the envelope identifies the key needed for decryption.

## Disabling MFA and recovery

An authenticated user must re-enter the current password and provide a fresh TOTP or unused recovery code to disable MFA. Disabling MFA increments the user's token version and revokes active sessions. Recovery-code regeneration requires password re-entry and a fresh TOTP code; previously issued codes are replaced.

## Automated coverage in this pull-request stack

The current stack includes:
- frontend enrollment and MFA login flows;
- browser end-to-end authentication/workflow tests;
- PostgreSQL concurrency tests for TOTP replay protection and tenant-isolation regressions;
- cleanup logic and tests for expired challenges and pending enrollments;
- regression tests for MFA cryptography, lifecycle, startup configuration, rate limiting and recovery codes.

The cleanup command is `python -m app.cleanup_expired_auth`. The stack also includes a systemd service and timer example. These artifacts still require deployment-specific review and operational validation.

## Operational requirements and limitations

- Configure `ECC_MFA_ENCRYPTION_KEY` and store it in a deployment secret manager. Keep previous keys until ciphertext and retained backups no longer depend on them. Key rotation is a documented operational procedure, not an automatically managed rotation service.
- Configure `REDIS_URL` in multi-worker/production deployments so the MFA rate limiter is shared. Redis errors fail closed. Without Redis, local fallback is permitted only when the explicit development/test setting `ECC_MFA_ALLOW_LOCAL_RATELIMIT=true` is enabled; it is not a multi-worker production control.
- Run Alembic migrations before deploying the API.
- The current pull request has passing automated CI, browser E2E, PostgreSQL concurrency and security workflows on its reviewed head. These checks do not replace an independent security review or prove production deployment behavior.
- Real secret-manager integration, key escrow/recovery, real Redis operations, deployment-specific systemd behavior, backup/restore with MFA keys, incident procedures and production monitoring remain to be validated.
- Do not enable this feature in production until independent security review and the operational validations above are complete.
