# Security policy

## Development status

ECC remains an early-development project and is not production-certified. Do not expose it to the public internet or store real sensitive or business-critical information until deployment controls are validated and the maintainer has completed a documented review. This is a single-maintainer project; independent approval is not an expected release gate.

## Implemented controls

- Password hashing uses Argon2 through pwdlib.
- API access uses signed bearer tokens, persisted sessions and server-side role checks.
- MFA TOTP secrets are encrypted with AES-256-GCM using a separate `ECC_MFA_ENCRYPTION_KEY`; tenant identifiers are bound as associated data.
- MFA enrollment, second-factor login, atomic TOTP replay prevention, account-scoped throttling, recovery-code issuance and one-time consumption, session invalidation and frontend controls are implemented.
- Password login throttling is enforced independently by client IP and a SHA-256 pseudonymous account key. Production deployments require shared Redis for both dimensions; readiness fails when that shared store is unavailable or missing.
- PostgreSQL regression coverage exercises MFA concurrency and login API scenarios.
- Tenant-scoped audit events are linked by SHA-256 hashes. Existing records are backfilled, writers serialize on the organization row on databases supporting row-level locks, and administrators can verify their organization's chain through `GET /api/v1/audit-events/integrity`.
- PostgreSQL backups require encryption by default. Plaintext opt-out is intended only for isolated synthetic development/test use.
- CI includes an encrypted PostgreSQL backup/restore drill using isolated temporary databases and synthetic data.
- Python and frontend dependency audits and container vulnerability scans run in CI; the workflows publish vulnerability evidence and CycloneDX SBOMs.
- Compose services enable `no-new-privileges`; API, migration and bootstrap-admin containers additionally drop all Linux capabilities. CI asserts these settings and runs the Compose/PostgreSQL smoke test.
- GitHub Actions include an OWASP ZAP Baseline workflow against a disposable Compose deployment. It performs unauthenticated spidering and passive analysis, saves reports as workflow artifacts, and does not run active attack rules.

## Important limitations

- The ZAP baseline is report-only during initial rollout. A completed scan is not a clean security assessment; findings still require triage.
- ZAP coverage currently includes the frontend root and Swagger UI route only. It does not import the OpenAPI specification, authenticate, test tenant boundaries, or exercise MFA.
- The ZAP action and scanner container image are pinned to immutable revisions/digests. Pinning prevents silent upstream image changes; it does not replace periodic, reviewed updates.
- The audit hash chain is tamper-evident, not tamper-proof. A sufficiently privileged database operator can rewrite the full chain. Independent immutable anchoring of chain-head hashes is not implemented.
- The current audit event taxonomy is incomplete. Unauthenticated login failures and MFA challenge events need a carefully designed system-actor/nullable-actor model. Never include passwords, TOTP secrets, bearer tokens, challenge tokens or recovery codes in audit details.
- PostgreSQL row-level locking is used to serialize audit writers. SQLite does not provide equivalent row locks; do not assume multi-writer concurrency guarantees on SQLite.
- CI restore drills do not establish production backup durability. Live S3 IAM/retention, immutable off-host copies, independent key escrow, real-host scheduling and measured RPO/RTO remain unverified.
- Production key provisioning, rotation and recovery need documented operational procedures.
- No independent penetration test, formal compliance assessment or production security certification is confirmed. This is an assurance limitation, not a pending repository approval step.
- Deployment still requires HTTPS at the public edge, secure secret storage, restrictive network rules, monitoring, alerting and incident response.
- Password reset, email verification, refresh-token rotation and self-service tenant signup are not implemented.
- Login throttling is temporary fixed-window protection, not a substitute for credential-stuffing detection, adaptive risk controls or monitoring.

## Minimum requirements before production

- Documented maintainer self-review, exact-head CI/security checks and explicit risk acceptance; optional external penetration testing is tracked separately.
- HTTPS, private API networking, secrets management and least-privilege deployment
- Tested MFA key provisioning, rotation and recovery
- Encrypted off-host backups, independent key escrow, immutable retention and measured restore objectives
- Independent immutable audit-chain anchoring, restricted database administration and retention controls
- Complete security event taxonomy without secret/token capture
- Monitoring, alerting, incident response and operational runbooks
- Dependency, container and application security scanning

## Vulnerability reporting

A private vulnerability reporting channel has not yet been confirmed. Do not publish exploit details in a public issue. Enable GitHub private vulnerability reporting or publish a dedicated security contact before inviting external users or contributors.

## Container vulnerability policy

- CI fails when Trivy reports a HIGH or CRITICAL container finding with a published fixed version. The gate applies to both API and frontend images and uses the scanner's `--ignore-unfixed` filter.
- CI also publishes a per-image summary of HIGH/CRITICAL findings for which Trivy reports no fixed version, alongside the full JSON reports and SBOMs.
- An unfixed finding is **not automatically accepted** merely because CI passes. Before production release, each unfixed HIGH/CRITICAL finding must be remediated, shown to be not applicable with documented evidence, or explicitly risk-accepted by the release owner with rationale, compensating controls, owner and review/expiry date.
- A green workflow means no *known fixed* HIGH/CRITICAL finding blocked the image at scan time. It does not mean the image has no vulnerabilities and is not production approval.
- Review scanner database freshness, upstream advisories and image provenance as part of scheduled dependency updates.
