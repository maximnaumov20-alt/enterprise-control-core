# Security policy

## Development status

ECC is an early-development project. Authentication, role checks, organization-scoped data access and basic audit events are implemented, but this is not a production security certification. Do not expose it to the public internet or store real sensitive or business-critical information until the remaining controls and an independent security review are complete.

## Implemented controls

- Passwords are hashed with Argon2 through pwdlib; plaintext passwords are never stored.
- API access uses short-lived signed bearer tokens. The signing key is supplied through `ECC_SECRET_KEY`; the API refuses authentication when it is missing. Keys shorter than 32 bytes are rejected.
- MFA TOTP secrets are encrypted with AES-256-GCM using the separate `ECC_MFA_ENCRYPTION_KEY` (32-byte base64url). Docker Compose requires this key and passes it only to the API container; keep it outside source control, back it up separately from the database, and use `ECC_MFA_ENCRYPTION_KEY_PREVIOUS` during controlled key rotation.
- A per-user `token_version` claim is checked on authenticated requests. Changing a password or changing a user's active state increments the stored version and invalidates that user's previously issued access tokens.
- The API container runs as a non-root user, has a health check and is not published directly to the host in the Compose deployment; browser traffic reaches it through the Nginx gateway. The frontend gateway binds to `127.0.0.1` by default, so it is not directly exposed to external interfaces unless an operator explicitly changes the bind address.
- The production frontend is served by Nginx with a same-origin API reverse proxy and baseline content-type, frame, referrer and content-security-policy headers.
- API responses under `/api/` set `Cache-Control: no-store` and `Pragma: no-cache`, including authentication responses, to prevent caches from retaining API payloads.
- Roles are `admin`, `editor` and `viewer`. The API enforces permissions server-side.
- Asset, software licence and maintenance request access is scoped to the authenticated user's organization. Maintenance records use composite foreign keys to prevent cross-organization asset and user references. Viewers can access only the maintenance requests they created. Organization IDs are never accepted from client request bodies.
- Software licence records store external contract references, not activation keys or other secrets. Employee directory access is restricted to administrators and editors.
- Asset inventory identifiers are unique within an organization rather than globally.
- Basic audit events are recorded for asset and user changes and are visible only to organization administrators.
- Users can change their password after authenticating; new passwords must be at least 12 characters.
- Each successful login creates a persisted session. Users can view their session list and revoke one session or all sessions from the security page. Session records currently do not store device fingerprints, browser details or IP addresses.
- Initial administrator creation is a deployment/bootstrap operation, not a public registration endpoint.
- Login throttling allows 10 attempts per client IP in a 60-second fixed window, using Redis as a shared counter store in the Compose deployment.

## Important remaining limitations

- Persisted per-login sessions support selective session revocation and account-wide logout. Access tokens are checked against their session record on authenticated requests. There is no refresh-token flow or token rotation yet.
- MFA enrollment, login challenge, TOTP verification, atomic replay protection, account-scoped throttling, recovery-code issuance and one-time consumption, session revocation and frontend controls are implemented in main (PRs #192–#205); PostgreSQL concurrency regression coverage is included in PR #207. PostgreSQL concurrency regression coverage for TOTP counter consumption, login-challenge consumption, recovery-code consumption and concurrent recovery-code replacement passed in CI (PR #207). Full end-to-end API validation and deployment validation remain outstanding. Password reset and email verification are not implemented.
- Audit events are application-level records, not tamper-proof or cryptographically chained. Database administrators can alter them.
- Organization provisioning is currently performed by the bootstrap command. There is no self-service tenant signup.
- There is no independent penetration test, formal threat model, production backup/restore certification or compliance assessment.
- Deployment still requires HTTPS at the public edge, secure secret storage, restrictive network rules, monitoring, dependency scanning and operational procedures. The Compose loopback binding is only a safer default, not a complete TLS or firewall configuration.

## Reporting a vulnerability

A private vulnerability reporting channel has not yet been configured. Do not publish exploit details in a public issue. Before inviting external users or contributors, the repository owner must enable GitHub private vulnerability reporting or publish a dedicated security contact.

## Minimum requirements before production

- Independent security review and penetration testing
- HTTPS at the deployment boundary and strict network access controls
- Complete PostgreSQL-backed MFA concurrency/integration validation, operational key management and secure account recovery acceptance
- Refresh-token rotation or another suitable revocation strategy
- Tamper-evident audit retention and restricted database administration
- Encrypted off-host backups and regularly tested restores
- Dependency, container and application security scanning
- Documented incident response, monitoring and retention policies

## Login rate limiting

The login endpoint allows 10 attempts per client IP in a 60-second fixed window.

Compose runs Redis and the API uses it as a shared counter store, so limits apply across API workers and instances that share the same Redis database. If Redis is unavailable, login requests fail closed with HTTP 503 rather than silently disabling throttling.

The in-memory limiter is only a development/test fallback when `REDIS_URL` is not configured. Do not use that fallback with multiple workers or API replicas.

The API obtains the client address from `X-Real-IP` when present. This header is trusted only because the supplied Nginx gateway overwrites it with the TCP peer address. Keep the API on a private network, do not publish its port directly, and use a trusted reverse proxy that overwrites `X-Real-IP`. The application intentionally does not trust arbitrary `X-Forwarded-For` values.


## Audit event integrity

Audit events are chained per organization with SHA-256 digests. Each event commits to its normalized timestamp, actor, action, entity reference, details, and the previous event digest. Writers serialize on the organization row in databases that support row-level locking. The administrator-only `GET /api/v1/audit-events/integrity` endpoint verifies the current tenant chain and reports the first invalid event.

This detects accidental or direct row-level edits, deletions, insertions, and chain breaks when the attacker cannot recompute and rewrite the entire chain. It is **tamper-evident, not tamper-proof**: a database owner or sufficiently privileged attacker who can rewrite every event can rebuild the chain. Production-grade independent evidence still requires periodically exporting chain-head digests to a separately controlled, append-only or immutable system. No such external anchoring is claimed by this implementation.
