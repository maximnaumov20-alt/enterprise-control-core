# MFA, authentication and RBAC review — 2026-11-27

## Scope and evidence

Reviewed the consolidated implementation on branch `audit/2026-11-27-followup`, commit
`7dafa3f11a58ba4a5477a6b27981b019e7ffa97b`.

Files inspected:
- `backend/app/main.py`: authentication/session dependency, role dependency, and all 39 route decorators in this module.
- `backend/app/mfa_routes.py`: MFA status, enrollment, confirmation, challenge verification, disable and recovery-code regeneration.
- `backend/app/mfa_models.py`: organization/user foreign keys, uniqueness and check constraints.
- `backend/tests/test_mfa_lifecycle.py` and `backend/tests/test_rbac.py`: lifecycle and role-matrix coverage.

This was a source review only. No tests were run in this review, and this document does not claim that every route or runtime configuration has been independently verified.

## Positive controls observed

- Normal password login creates an `AuthSession` and issues an access token containing its session ID.
- Session-bound tokens are checked against the stored session, user ID, organization ID, token version, revocation timestamp and expiry.
- MFA challenges store a digest of the random challenge token, have a five-attempt ceiling, and expire.
- TOTP replay protection uses a conditional database update on the last accepted counter.
- Recovery codes are stored as password hashes and consumed with a conditional update, preventing a second successful consumption.
- MFA factor, challenge and recovery-code records carry organization/user ownership constraints.
- User, asset, department, employee, maintenance, software-license and audit-event routes inspected apply organization filters or validate same-organization references.
- RBAC tests exercise representative editor and viewer permissions. Tenant-isolation tests exist separately in PR #151.

## Historical finding: session-less JWTs were accepted (fixed in the current PR head)

**Baseline:** this finding was confirmed on the originally reviewed commit `7dafa3f11a58ba4a5477a6b27981b019e7ffa97b`.

**Status on PR #148 head `ac83081138bfb8f42b0211728e16c72cc568e5d4`: FIXED.**

The current implementation now enforces session-bound access tokens:

- `create_access_token(user, session_id: str)` requires a non-empty session ID and always writes it as the `sid` claim.
- `get_current_user` rejects a missing or empty `sid` before loading the user.
- The referenced `AuthSession` must exist and match the authenticated user's ID, organization ID and token version; it must also be unrevoked and unexpired.
- `backend/tests/test_api.py::test_access_token_without_session_id_is_rejected` constructs a correctly signed legacy-shaped token without `sid` and verifies that the API returns HTTP 401.

The earlier recommendation to remove the optional session-less-token path has therefore been implemented in this branch. This is an intentional compatibility cutoff: legacy tokens without `sid` are rejected and clients must authenticate again after deploying the change. The finding is closed for this reviewed head; it must not be carried forward as an unresolved current-code defect.

This verification is a source-and-regression-test review of the stated PR head. It does not replace an independent security review or prove every authentication path is defect-free.

## Remaining verification

- Route-by-route review of any routers outside `main.py` is still required; the MFA router was inspected, but other routers may be added later.
- Automated cross-tenant coverage does not prove isolation for every future endpoint or query.
- Concurrent MFA behavior should continue to be exercised against PostgreSQL, not SQLite alone.
- Reverse-proxy trust and rate-limit identity depend on deployment configuration. The application reads `X-Real-IP`; the reviewed deployment configuration must continue to ensure the trusted gateway overwrites client-supplied values and the API is not exposed around that gateway.
- External penetration testing, independent-host backup restoration, production rollout and licensing/IP review remain outstanding.

## CI state on the follow-up head — 2026-11-29

The earlier statement that no workflow runs were visible refers to the historical baseline commit `7dafa3f11a58ba4a5477a6b27981b019e7ffa97b`. It is superseded for the current PR #148 head `ac83081138bfb8f42b0211728e16c72cc568e5d4`.

All four current-head workflows completed successfully:

- [ECC CI #46269699567](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46269699567) — success.
- [ECC Security Scan #46269699542](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46269699542) — success.
- [Frontend browser E2E #46269699548](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46269699548) — success.
- [MFA PostgreSQL concurrency #46269699560](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46269699560) — success.

These runs validate the current PR head only for the checks they execute. They do not establish independent approval, live infrastructure readiness, or production acceptance.
