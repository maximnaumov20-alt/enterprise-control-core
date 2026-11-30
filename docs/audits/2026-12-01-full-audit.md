# Enterprise Control Center: full technical audit

- **Date:** 2026-12-01
- **Repository:** `maximnaumov20-alt/enterprise-control-core`
- **Audited ref:** `main`
- **Audited commit:** `cdaeeb6b86b929e4cfdb0a259840a3a4e430dbab` (PR #216)
- **Method:** repository and source review, configuration/documentation review, inspection of recorded GitHub Actions results and open pull requests
- **Production access:** none; no production or sensitive data used
- **Classification:** engineering audit, not a penetration test, compliance assessment or production certification

## Executive summary

ECC has a meaningful security foundation for an early-development product: organization-scoped API access, server-side role checks, persisted sessions, Argon2 password hashing, TOTP MFA with encrypted secrets, atomic replay/recovery operations, Redis-backed MFA throttling, session revocation, tenant-scoped audit events, PostgreSQL migration coverage, encrypted-backup defaults and a CI restore drill.

**ECC is not production-ready.** No critical exploitable vulnerability was confirmed during this source review, but this is not evidence that none exists. The most important remaining release gates are operational security, independent review, backup/key custody, audit-chain anchoring, licensing and correcting misleading operational documentation.

The audit found two confirmed documentation defects:
1. `docs/DATABASE.md` still describes plaintext backup creation as the default when no age recipient is configured. The current backup script refuses that operation unless the explicit development/test-only `ECC_BACKUP_ALLOW_UNENCRYPTED=true` opt-out is set.
2. `docs/PROJECT-STATUS.md` records an obsolete main SHA and stops its verified baseline at PR #212, although PRs #213–#216 are already merged. The README and roadmap also contain status wording that does not fully reflect the merged audit-chain, PostgreSQL MFA and backup work.

## Scope and evidence

Reviewed the current main branch and relevant files, including:

- `README.md`, `docs/PROJECT-STATUS.md`, `docs/ROADMAP.md`
- `docs/SECURITY.md`, `docs/ACCESS_CONTROL.md`, `docs/DATABASE.md`, `docs/PRODUCTION-DEPLOYMENT.md`
- `backend/app/main.py`, MFA encryption/enrollment/challenge/rate-limit/store modules
- `backend/tests/test_mfa_enrollment.py`, database migration environment
- `frontend/src/App.tsx`, `frontend/src/api.ts`, Nginx configuration and Dockerfiles
- `docker-compose.yml`, `.env.example`, `.gitignore`
- PostgreSQL backup, restore and S3 orchestration scripts
- CI and security workflow definitions, dependency lock inputs and frontend lockfile
- Open PR inventory and CI/security results for PR #222

### Current repository and PR state

- `main` is at `cdaeeb6b86b929e4cfdb0a259840a3a4e430dbab`.
- PRs #213, #214, #215 and #216 are merged into main.
- PR #222 is the only open PR observed during this audit. It adds a test-only rollback regression for MFA disablement; it is not part of the audited main commit.
- PR #222 ECC CI run #856 and Security Scan run #667 completed successfully. The seven required jobs passed: backend/API tests, frontend build, Docker build/Compose smoke, shell validation, Python dependency audit, frontend dependency audit and container image vulnerability scan. The optional archive-recovery evidence job was skipped.
- PR #222 remains open and unmerged. Passing CI does not itself satisfy any repository review/approval rule.
- The repository is public and the default branch is `main`.

## Confirmed strengths

### Authentication and authorization

- Password hashes use Argon2 through pwdlib.
- Access JWTs are short-lived and validated for issuer, audience, type and signature.
- Each access token is bound to a persisted authentication-session record. The API checks user activation, token version, session ownership, tenant ownership, revocation and expiry.
- Password changes and account deactivation increment token version and persist revocation of active sessions.
- Logout, logout-all and session-specific revocation are implemented.
- Roles are checked server-side; frontend control visibility is not treated as an authorization boundary.
- User administration and business-record queries reviewed in the main module apply organization scoping.
- Cross-organization relationships use composite foreign keys in important models, including employees/departments, maintenance requests/assets/users and MFA/session records.

### MFA

- TOTP secrets are encrypted with AES-256-GCM using a separate MFA key and tenant/user-bound associated data.
- Enrollment requires authenticated proof and confirmation before activation.
- TOTP replay prevention and recovery-code consumption use conditional database updates.
- Recovery codes are hashed and one-time use.
- Login challenges are short-lived and store token hashes rather than plaintext challenge tokens.
- MFA rate limiting is account- and tenant-scoped and fails closed when a shared Redis store is required but unavailable.
- The login flow does not issue a normal authenticated session before successful second-factor verification.
- PostgreSQL concurrency and MFA login API scenarios have dedicated CI coverage.

### Tenant isolation and data integrity

- The API derives organization scope from the authenticated user rather than accepting a client-selected organization for ordinary tenant operations.
- Reviewed list/detail/update operations for assets, users, employees, maintenance requests and software licences include organization constraints.
- Several cross-tenant references are additionally constrained by composite foreign keys.
- Optimistic version checks protect key mutable records against stale updates.
- Audit events are tenant-scoped and written in the same transaction as the business operation.
- PR #212 added per-organization SHA-256 hash chaining, historical backfill and an administrator-only integrity endpoint.

### Deployment and backup safeguards

- Docker Compose publishes the frontend on loopback by default and does not publish API, PostgreSQL or Redis host ports.
- API and database containers run on the private Compose network; the API container runs as a non-root user.
- Nginx overwrites client-supplied identity headers and trusts forwarded client addresses only from explicitly configured proxy CIDRs.
- SPA responses have a restrictive Content Security Policy and baseline browser security headers.
- API responses disable caching.
- PostgreSQL backup creation requires age encryption by default. Plaintext creation requires an explicit opt-out intended only for isolated synthetic development/test data.
- Scheduled backup orchestration requires encryption and S3 configuration, prevents overlapping jobs and selects an archive created by the current run.
- CI includes an encrypted PostgreSQL restore drill using isolated temporary databases and synthetic data.

## Findings and remediation priorities

### F-01 — Backup documentation contradicts enforced encryption policy

**Severity:** Medium  
**Status:** Confirmed documentation defect  
**Evidence:** `docs/DATABASE.md` says that without `ECC_BACKUP_AGE_RECIPIENT` the script creates an unencrypted dump and prints a warning. `scripts/backup-postgres.sh` now exits before creating the backup unless a recipient is configured or `ECC_BACKUP_ALLOW_UNENCRYPTED=true` is explicitly supplied.

**Risk:** An operator following the documented procedure can misunderstand the real backup policy and may deliberately enable the plaintext exception without appreciating its narrow development/test scope.

**Action:** Update the backup guide to state that encryption is mandatory by default, document the explicit opt-out as synthetic development/test-only, and align all examples with the current script behavior.

### F-02 — Project status and roadmap metadata are stale

**Severity:** Medium  
**Status:** Confirmed documentation defect  
**Evidence:** `docs/PROJECT-STATUS.md` records main as `44684ed...` (PR #212), while audited main is `cdaeeb6...` (PR #216). Its baseline does not include merged PRs #213–#216. The README still describes tamper-evident audit storage as outstanding even though the tenant-scoped hash chain is merged. Some statements about PostgreSQL MFA validation are also behind the merged PR #207 and #209 work.

**Risk:** Developers, reviewers and potential buyers cannot reliably distinguish delivered functionality from pending work. This undermines release decisions and due diligence.

**Action:** Refresh the main SHA, merged PR inventory, CI evidence, current open PR list and remaining limitations in one documentation-only PR. Avoid copying a readiness percentage without a defined measurement model.

### F-03 — No root software licence is present

**Severity:** High release/legal blocker  
**Status:** Confirmed  
**Evidence:** The repository root has no `LICENSE` file. The project is public and the README describes it as source-available; draft licensing material is not a binding licence grant.

**Risk:** Users and prospective commercial customers cannot determine their permissions to use, modify, distribute or commercially exploit the code. Ownership and contributor-rights questions remain unresolved.

**Action:** Do not advertise a commercial licence or invite external contributions under ambiguous terms. Complete a third-party dependency and bundled-asset provenance review, then obtain qualified legal review and publish an explicit licence and contributor terms.

### F-04 — Vulnerability disclosure channel is not established

**Severity:** Medium  
**Status:** Confirmed documentation gap; GitHub account-level private reporting setting not independently inspected  
**Evidence:** `docs/SECURITY.md` explicitly says a private vulnerability reporting channel has not been confirmed. No `.github/SECURITY.md` file was found at the audited ref.

**Risk:** External researchers may disclose security defects in public issues, exposing exploit details before a fix is available.

**Action:** Enable GitHub private vulnerability reporting or publish a monitored security contact and a clear disclosure policy. Verify the setting from repository security configuration.

### F-05 — Audit hash chain has no independent immutable anchor

**Severity:** High operational integrity risk  
**Status:** Confirmed limitation  
**Evidence:** The hash chain is stored in the same database as the events. The security documentation correctly states that a sufficiently privileged database operator can rewrite the complete chain. Independent immutable chain-head anchoring is not implemented.

**Risk:** The chain detects partial or unauthorized record modification but cannot provide strong evidence against a privileged database attacker who can rewrite the entire history.

**Action:** Export signed chain-head checkpoints to a separately administered append-only or immutable storage system. Define key custody, checkpoint frequency, retention, verification and alerting. Keep the existing documentation explicit that the current chain is tamper-evident, not tamper-proof.

### F-06 — Production backup and disaster recovery are not operationally accepted

**Severity:** High production-readiness blocker  
**Status:** Confirmed unverified operational work  
**Evidence:** CI validates the encrypted restore path with isolated synthetic PostgreSQL databases. Repository documentation does not establish a live production S3 IAM/retention configuration, immutable off-host retention, independent age-key escrow, scheduled host execution, restore rehearsal against the intended deployment, or measured RPO/RTO.

**Risk:** Successful CI tests do not guarantee that an operator can recover a real deployment after host loss, credential loss, bucket-policy error or key loss.

**Action:** In a controlled non-production environment, validate least-privilege S3 permissions, versioning/Object Lock where required, key escrow and recovery, scheduled execution, alerting, download/decrypt/restore, and measured RPO/RTO. Do not use production data for this validation.

### F-07 — Password login throttling is IP-scoped, not account-scoped

**Severity:** Medium security hardening  
**Status:** Confirmed design limitation in reviewed login path  
**Evidence:** `backend/app/main.py` keys the password-login limiter as `ecc:auth:login:{client_ip}`. The account-scoped MFA limiter is separate and does not protect the initial password-only authentication step.

**Risk:** Distributed attempts from multiple source IPs can avoid a single IP bucket while targeting the same account. In non-Compose deployments without Redis, the general login limiter falls back to process-local memory, which is not shared across multiple API workers.

**Action in this PR:** Add a second fixed-window limiter keyed by an HMAC-SHA-256 of the normalized attempted username, alongside the existing client-IP limiter. Production configuration requires shared Redis and readiness fails if it is unavailable. Regression coverage verifies that changing source IPs does not bypass the account bucket. Remaining validation: multi-worker deployment behavior and denial-of-service trade-offs need controlled operational testing.

### F-08 — Container and workflow supply-chain controls can be stronger

**Severity:** Medium hardening  
**Status:** Confirmed configuration gap  
**Evidence:** Dockerfiles and Compose use mutable image tags rather than immutable digests. GitHub Actions are referenced by major-version tags (for example, `actions/checkout@v7`). The Trivy workflow fails on CRITICAL vulnerabilities and uses `--ignore-unfixed`; it does not currently gate on HIGH findings.

**Risk:** Builds can change when upstream tags move, and high-severity known vulnerabilities may not block a PR. Major-tag actions are less resistant to upstream tag compromise than full-SHA pinning.

**Action:** Pin production base images and third-party actions to reviewed immutable digests/SHAs with a controlled update process. Decide and document the vulnerability threshold; consider failing on HIGH and CRITICAL while triaging unfixed findings explicitly. Preserve SBOMs as release artifacts and add a licence/provenance review.

### F-09 — Backend application module is overly concentrated

**Severity:** Medium maintainability and change-risk  
**Status:** Confirmed architectural debt  
**Evidence:** `backend/app/main.py` contains application construction, ORM models, schemas, authentication, audit persistence and a large set of business routes. MFA and persistence modules import model definitions and helpers back from `app.main`.

**Risk:** The module creates tight coupling and circular-import sensitivity, makes security boundaries harder to review and increases the chance that unrelated changes affect authentication or data access.

**Action:** Extract models, database/session configuration, auth dependencies, audit service and domain routers incrementally. Preserve behavior with contract/API tests and keep tenant-scoping logic centralized and explicit. Do not perform a broad rewrite.

### F-10 — Audit integrity verification loads the tenant's complete history

**Severity:** Low/Medium scalability risk  
**Status:** Confirmed implementation characteristic; impact unmeasured  
**Evidence:** `GET /api/v1/audit-events/integrity` loads all audit events for the organization into memory and verifies them in one request. The ordinary audit listing is bounded, but the integrity endpoint has no pagination or asynchronous job boundary.

**Risk:** As event history grows, integrity checks can consume increasing memory and request time, potentially affecting API availability for large tenants.

**Action:** Measure with synthetic large histories. Consider chunked verification using a stable checkpoint/cursor, background verification jobs and persisted verification summaries. Preserve full-chain ordering and make partial verification clearly distinguishable from a complete result.

### F-11 — Frontend build is gated, but package-level unit-test command is absent

**Severity:** Low/Medium test coverage gap  
**Status:** Confirmed package configuration; broader E2E coverage not exhaustively inventoried  
**Evidence:** `frontend/package.json` defines `dev`, `build` and `preview`, but no unit-test script. The required CI frontend job runs TypeScript compilation and Vite build.

**Risk:** A successful build does not prove component behavior, accessibility, keyboard operation, validation, error states or MFA interaction correctness.

**Action:** Add focused tests for API client behavior, role-sensitive controls, MFA enrollment/challenge/recovery flows, session expiry and failure states. Keep browser E2E for critical user journeys and avoid duplicating tests that already exist in other workflows.

### F-12 — MFA audit-failure rollback coverage is incomplete on main

**Severity:** Low verification gap  
**Status:** Confirmed current-main coverage gap; candidate test is open in PR #222  
**Evidence:** PR #222 adds a test for MFA disablement when audit persistence fails. The test explicitly calls `session.rollback()` after the simulated exception. It does not itself prove the full FastAPI request dependency teardown behavior, and equivalent audit-failure tests for enrollment confirmation and recovery-code regeneration are not yet present in main.

**Risk:** Transaction atomicity is central to MFA lifecycle operations. The existing test proves rollback when the session is rolled back, but does not cover every lifecycle path or the request-level exception boundary.

**Action:** After PR #222 is reviewed and merged under repository policy, add targeted tests for confirmation and recovery-code regeneration. Add an API-level test for request/session teardown rollback if the dependency boundary is relied upon as the guarantee. Assert credential state, recovery-code state, TOTP counter, token version and persisted session revocation.


### F-13 — Open issue tracker contains obsolete implementation and governance snapshots

**Severity:** Low/Medium project-governance risk  
**Status:** Confirmed  
**Evidence:** Open issue #139 still treats PR #148 as the active MFA implementation and repeats old acceptance items, although the current MFA implementation was delivered through PRs #192–#205 and additional PostgreSQL validation landed in #207 and #209. Open issue #142 still reports 10 open PRs and a November 29 main SHA, while the current audit found a different main baseline and only PR #222 open before this audit's own PR was created.

**Risk:** The issue tracker can send future work toward archived branches, duplicate already-completed tasks and misstate the current merge queue.

**Action:** Reconcile #139 and #142 against current main and current PRs. Close or rewrite them only after preserving any still-valid acceptance gates; keep one canonical current governance tracker and avoid maintaining competing status snapshots.

## Areas reviewed with no confirmed defect in this pass

- JWT validation includes issuer, audience, algorithm allowlist, token type and persisted session binding.
- Tenant ownership is checked for authentication sessions and reviewed resource routes.
- Password-only login does not issue a session when MFA is enabled; it creates a second-factor challenge.
- MFA key absence is handled fail-closed for MFA operations.
- MFA challenge/recovery data is tenant-scoped and one-time operations use conditional persistence updates.
- The Compose default keeps data services off published host ports and binds the frontend to loopback.
- Nginx does not trust arbitrary forwarded client-address headers by default.
- `.env` and local database/backup paths are excluded by `.gitignore`; `.env.example` contains blank secret placeholders.
- CI runs backend tests, migration checks, frontend build, Docker/Compose smoke, shell checks and dependency/container scans.

“No confirmed defect” means only that no issue was identified in the reviewed source/configuration paths; it is not a guarantee of security.

## Unverified areas and explicit exclusions

The following were not verified and must not be represented as completed:

- Live production deployment, external HTTPS edge, firewall and network segmentation
- Live S3 IAM, Object Lock/retention, bucket policy, durability and key escrow
- Real scheduled backup execution, restore rehearsal, RPO/RTO and disaster recovery
- Secret scanning, GitHub private vulnerability reporting state and all repository ruleset settings
- Independent code review, penetration testing, threat modelling workshop or compliance assessment
- Complete dependency and bundled-asset licence/provenance inventory
- Load testing, large-tenant audit-chain performance and multi-worker failure testing
- Full manual UI accessibility and browser compatibility review
- Branch-by-branch provenance and safe deletion analysis of every historical remote ref

## Recommended order of work

1. Correct `docs/DATABASE.md` backup instructions and refresh stale project status/roadmap metadata.
2. Complete PR #222 review under repository rules; add the remaining MFA transaction rollback tests.
3. Add account-level password-login throttling and require shared Redis in documented multi-worker production configuration.
4. Establish private vulnerability disclosure and resolve the licence/IP model.
5. Pin images/actions and strengthen vulnerability and licence/provenance gates.
6. Implement independent audit-chain anchoring and scalable integrity verification.
7. Complete controlled backup/key-recovery/restore acceptance, deployment monitoring and RPO/RTO rehearsal.
8. Refactor `backend/app/main.py` incrementally with behavior-preserving tests.
9. Add frontend behavior/accessibility tests and independent security review before any production pilot.

## Release decision

**Decision: not production-ready; no production pilot with sensitive or business-critical data.**

The project has a solid and increasingly testable security foundation, but operational controls, independent validation, licensing and several hardening items remain release gates. CI success is evidence about the tested commit and tested workflow paths only; it is not production certification.

No production data was accessed. No destructive actions, branch deletions, production changes or direct commits to `main` were performed.
