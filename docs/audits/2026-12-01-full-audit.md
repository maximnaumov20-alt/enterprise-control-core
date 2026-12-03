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

**ECC is not production-ready.** No critical exploitable vulnerability was confirmed during this source review, but this is not evidence that none exists. The most important remaining release gates are operational security, documented single-maintainer validation, backup/key custody, audit-chain anchoring, licensing and correcting misleading operational documentation. Independent approval is unavailable and is not a pending merge gate.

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
- Open PR inventory and current CI/security results for PRs #222 and #223

### Current repository and PR state

- `main` is at `cdaeeb6b86b929e4cfdb0a259840a3a4e430dbab`.
- PRs #213, #214, #215 and #216 are merged into main.
- PR #222 adds test-only MFA audit-write rollback regressions and is not part of the audited main commit. Its current head `0ac49c7faec799d357f0aae3a661b0d18cc7323d` passed exact-head ECC CI #904 and Security Scan #715.
- PR #223 contains the full audit, login throttling hardening and supply-chain controls. Its current head `468e32a7ad1347570028313e10fca11e353b568b` passed exact-head ECC CI #902 and Security Scan #713.
- Both PRs remain open and unmerged. The active ruleset requires zero approving reviews; this is consistent with the single-maintainer model. Maintainer self-review, exact-head required checks and explicit risk tracking are the applicable controls.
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

### F-07 — Password login throttling and account lockout trade-off

**Severity:** Medium security hardening  
**Status:** Account-level control implemented in this PR; operational and abuse-resistance validation remain open  
**Evidence:** The audited baseline keyed the password-login limiter only by client IP, allowing distributed attempts to avoid one IP bucket. This PR adds an account bucket derived from an HMAC-SHA-256 of the normalized attempted username. The account bucket is checked without mutation before password verification and increments only after failed authentication, so successful logins do not consume the failure budget. Production configuration requires shared Redis and readiness fails if it is unavailable.

**Risk:** An attacker can still intentionally consume the failure budget for a targeted account and temporarily deny legitimate login. The current default is 20 failed attempts per 300 seconds. Concurrent requests that pass the read-only pre-check before earlier failures are recorded may complete in flight; later requests are blocked. The IP limiter remains a separate coarse control. Multi-worker and denial-of-service behavior have not been operationally load-tested.

**Action in this PR:** Add HMAC-keyed account throttling, fail-closed Redis behavior, and regression coverage for cross-IP bypass, HMAC-only keys, Redis failure, readiness, and successful-login non-consumption. Remaining validation: controlled multi-worker concurrency, account lockout/DoS trade-offs, monitoring and recovery behavior.

### F-08 — Container and workflow supply-chain controls can be stronger

**Severity:** Medium hardening  
**Status:** Image and action references pinned on this PR branch; vulnerability-threshold policy and routine provenance review remain open  
**Evidence:** This PR pins all external GitHub Actions in the CI/security workflows to full commit SHAs and pins the Python, Node, Nginx, PostgreSQL, Redis, Trivy and Syft images to official multi-platform image-index digests. The exact image tags, digests, source metadata URLs and update procedure are recorded in `docs/CONTAINER-IMAGE-PINS.md`. The Trivy workflow still fails on unfixed CRITICAL vulnerabilities and uses `--ignore-unfixed`; it does not currently gate on HIGH findings.

**Risk:** Immutable references prevent upstream tag movement from silently changing selected build inputs, but they do not prove that the pinned images are free of vulnerabilities or current. HIGH-severity findings may not block a PR, and unfixed findings remain excluded from the current Trivy gate.

**Action completed in this PR:** Pin third-party GitHub Actions to full commit SHAs and all external container images used by Dockerfiles, Compose and security scanning to reviewed registry digests. Document the provenance sources and a controlled update procedure. These changes remain outside `main` until merge.

**Remaining action:** Define a vulnerability policy that explicitly handles HIGH/CRITICAL and unfixed findings, review image provenance/signatures where available, and maintain a scheduled digest update process. Preserve SBOMs and add a licence/provenance review.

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

### F-12 — MFA audit-failure rollback coverage is awaiting merge and request-boundary verification

**Severity:** Low verification gap  
**Status:** Expanded candidate coverage in PR #222; not yet in main  
**Evidence:** PR #222 now adds three audit-write failure tests: MFA disablement, enrollment confirmation and recovery-code regeneration. Each fails on the second audit write after the first audit event has been flushed into the uncommitted transaction, closes the request session, and checks persisted state through a fresh session. The tests cover credential state, recovery codes, TOTP replay counter, token version, active sessions and audit-row rollback. This models request-session teardown but does not independently prove the full FastAPI HTTP dependency boundary.

**Risk:** Transaction atomicity is central to MFA lifecycle operations. The tests exercise all three mutation paths but rely on an explicit rollback call rather than proving the actual request/session exception boundary.

**Action:** Consider merging PR #222 after exact-head required checks pass and the maintainer's self-review is documented. A focused API/dependency-level test may still be useful if request teardown is intended to be the formal rollback guarantee. Do not describe the test-only PR as a production behavior change.


### F-13 — Open issue tracker contained obsolete implementation and governance snapshots

**Severity:** Low/Medium project-governance risk  
**Status:** Corrected in this PR; keep the tracker current as PRs change  
**Evidence:** Issues #139 and #142 contained obsolete PR #148 implementation references, old acceptance gates and a stale November 29 branch/PR inventory. Both issues were rewritten: #139 now records the merged MFA implementation and remaining operational acceptance gates; #142 is the canonical governance/release-readiness tracker with current PR #222/#223 state and outstanding blockers.

**Risk:** The issue tracker can drift again as PRs merge or new acceptance evidence becomes available.

**Action:** Maintain #142 as the single current governance tracker. Update it only when the main SHA, open PR queue or release blockers materially change; avoid duplicating a second status snapshot in other issues.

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

1. Complete the maintainer's documented self-review of PR #222 and decide whether the API/dependency-level rollback test is needed.
2. Complete the maintainer's documented self-review of PR #223, including account-limiter failure-only accounting; exact-head CI and security checks are currently passing.
3. Validate account throttling under controlled multi-worker concurrency and assess the 20-failures/300-seconds account lockout trade-off.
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


## Post-audit validation addendum (2026-12-01)

This addendum records evidence generated after the audited `main` baseline. It does not change the audited commit or imply that PR #223 has been merged.

### PR #223 container scan after runtime-image cleanup

- PR head: `aeec8a44601a1b87344bba2aaaa72c0add65b402`.
- ECC CI run #888: completed successfully.
- ECC Security Scan run #699: completed successfully.
- Security evidence artifact: `ecc-container-security-evidence` (artifact ID `15436053697`).
- API image Trivy report: 53 HIGH, 79 MEDIUM, 81 LOW and 13 UNKNOWN OS-package findings; no CRITICAL findings.
- API image Python-package findings: none in the fresh Trivy report.
- Frontend image Trivy report: no vulnerability findings.
- The API CycloneDX SBOM no longer lists pip, setuptools, msgpack, urllib3 or certifi as runtime components. The Dockerfile now removes pip and setuptools after installing the hash-locked application requirements.

The Python finding reduction is confirmed by the new report and SBOM. The remaining 53 HIGH findings are Debian OS-package findings; Trivy reports no fixed version for them in this scan. Multiple findings map to a smaller set of underlying CVEs across related packages, so the count is not a count of 53 distinct defects. Applicability and reachability have not been independently established.

The Security Scan still gates only on unfixed CRITICAL findings and uses `--ignore-unfixed`. Its success must not be interpreted as acceptance of the remaining HIGH findings or as a production security clearance.

### Follow-up required

1. Triage the remaining Debian HIGH findings by unique CVE, package, affected code path and upstream Debian status.
2. Record explicit risk acceptance or mitigation for findings with no available fixed package version; do not suppress them merely to obtain a green workflow.
3. Decide whether the production release policy blocks all HIGH findings, only reachable/exploitable HIGH findings, or permits documented time-limited exceptions.
4. Keep PR #223 open until its documented maintainer self-review is complete and material security risks are fixed or explicitly accepted. Independent approval is not expected in the single-maintainer model.



### Debian Security Tracker cross-check

The API image's remaining HIGH findings were cross-checked against the official Debian Security Tracker for the Debian 13 (trixie) package set. This confirms that at least a subset are real distro-tracked issues, not merely scanner noise:

- **util-linux:** CVE-2026-76642, CVE-2026-78408, CVE-2026-78409 and CVE-2026-78410 are marked vulnerable in trixie, with no DSA at the time checked. The tracker lists fixes in forky/sid; this does not establish a safe fix available in the current trixie repository.
- **OpenSSL:** CVE-2026-107494 and CVE-2026-124709 are marked vulnerable in trixie, with no DSA and postponed status.
- **SQLite:** CVE-2026-119373, CVE-2026-119374 and CVE-2026-119379 are marked vulnerable in trixie, with no DSA; the tracker lists fixes in forky/sid.
- **ncurses:** CVE-2025-69720 is marked vulnerable in trixie, with no DSA.
- **systemd:** CVE-2026-16742 is marked vulnerable in trixie, with no DSA.
- **Perl:** CVE-2026-9538 is marked vulnerable in trixie, with no DSA and postponed status.

Official package-status references:
- [Debian util-linux tracker](https://security-tracker.debian.org/tracker/source-package/util-linux)
- [Debian OpenSSL tracker](https://security-tracker.debian.org/tracker/source-package/openssl)
- [Debian SQLite tracker](https://security-tracker.debian.org/tracker/source-package/sqlite3)
- [Debian ncurses tracker](https://security-tracker.debian.org/tracker/source-package/ncurses)
- [Debian systemd tracker](https://security-tracker.debian.org/tracker/source-package/systemd)
- [Debian Perl tracker](https://security-tracker.debian.org/tracker/source-package/perl)

**Assessment:** The package count in Trivy overstates the number of unique underlying issues because one source-package CVE can be reported against several installed binary packages. However, the tracker confirms genuine unresolved Debian 13 findings. Do not waive these solely because the package maintainer has not yet published a DSA. The image remains unsuitable for a production security sign-off until each finding is assessed for reachability/exposure and either fixed, removed through a tested image design, or formally risk-accepted with an expiry and compensating controls.



### Exact CVE inventory from the latest API image report

The 53 HIGH Trivy records represent **13 distinct CVE identifiers**, repeated across packages belonging to the same Debian source packages. The latest artifact confirms this exact set:

- util-linux: `CVE-2026-76642`, `CVE-2026-78408`, `CVE-2026-78409`, `CVE-2026-78410`
- OpenSSL: `CVE-2026-107494`, `CVE-2026-124709`
- SQLite: `CVE-2026-119373`, `CVE-2026-119374`, `CVE-2026-119379`
- ncurses: `CVE-2025-69720`
- systemd: `CVE-2026-16742`
- Perl Archive-Tar: `CVE-2026-9538`
- acl: `CVE-2026-54369`

The acl tracker was checked separately after the earlier cross-check: Debian trixie is marked vulnerable for `CVE-2026-54369`, with no DSA; the tracker lists the fix in forky/sid at acl 2.4.0-1. This CVE was omitted from the earlier prose list, so this section is the corrected inventory.

The CI run on audit commit `a967913f3e10d518bbae898f789e6fc04e1fb4d3` subsequently completed: ECC CI #890 passed (frontend build, shell validation, backend tests and Docker build); the recovery-evidence job was skipped. Security Scan #701 passed and published artifact `15437465368`. The artifact independently confirms 53 HIGH package records / 13 unique CVEs in the API image, zero Python-package findings, and zero frontend findings. The CRITICAL-only gate remains unchanged.


### Base-image alternative assessment

A blind switch from Debian slim to the official `python:3.12-alpine` image is **not approved as a remediation**. The official Docker Hub image details for the current multi-platform tag report 38 vulnerability records in the image itself, including `CVE-2026-4738` in zlib at CVSS 9.4 (Critical), plus findings in SQLite and OpenSSL. The published index/manifest digest shown there is `sha256:c5ba3deef00c7758561a0f03c26f44f10589263d40e732b8748e0d1f38f6dd89`. This is a registry-side inventory, not an ECC-specific Trivy scan, so it is only a screening signal. The Alpine candidate has not been built against the current hash-locked runtime requirements and must not replace the tested Debian image without a reproducible build, runtime tests, and a fresh SBOM/vulnerability comparison.

Decision: retain the currently tested Debian-based image for this PR. Do not switch distributions merely to make the scanner count smaller. Continue by investigating package-level minimization and whether a separately tested minimal runtime can preserve Python's required native libraries and SQLite development/test fallback. No CVE is marked accepted or suppressed by this assessment.

Source: [Official Docker Hub Python 3.12 Alpine image details](https://hub.docker.com/layers/library/python/3.12-alpine/images/sha256-cc2489c87d62a1e0bcdedc3a0a802ae7acb4024d367c778297f6a72df7fb4408?tab=layers).

### Current-head verification after audit correction

For commit `40e5c81970551547d3c0ddc81ccb48d853e72c4c`, ECC CI #891 and Security Scan #702 both completed successfully. CI passed frontend build, shell validation, backend tests and Docker build; the optional recovery-evidence job was skipped. Security passed Python dependency audit, frontend dependency audit and container scan. Artifact `15437495529` was downloaded and inspected: API image still has 53 HIGH records across 13 unique CVEs, 79 MEDIUM, 81 LOW and 13 UNKNOWN; no Python package findings; frontend image has no findings. The workflow's enforced container gate remains unfixed CRITICAL-only, so successful status does not mean all HIGH findings are resolved.


### Security Scan #703 evidence and package-level triage

For commit `191a7ea9a54803ca597b6e79ca4a2d604d5e9d9d`, Security Scan #703 completed successfully. Artifact `15437530907` was downloaded and inspected directly. API image report: 226 package vulnerability records (53 HIGH, 79 MEDIUM, 81 LOW, 13 UNKNOWN); Python package result set is empty; frontend report has no findings. The 53 HIGH records map to 13 distinct CVE IDs, not 53 separate CVEs.

The HIGH inventory maps to these installed Debian packages:
- util-linux family: `bsdutils`, `libblkid1`, `liblastlog2-2`, `libmount1`, `libsmartcols1`, `libuuid1`, `login`, `mount`, `util-linux` (four CVEs: `CVE-2026-76642`, `CVE-2026-78408`, `CVE-2026-78409`, `CVE-2026-78410`);
- SQLite: `libsqlite3-0` (three CVEs: `CVE-2026-119373`, `CVE-2026-119374`, `CVE-2026-119379`);
- OpenSSL: `libssl3t64`, `openssl`, `openssl-provider-legacy` (two CVEs: `CVE-2026-107494`, `CVE-2026-124709`);
- ncurses: `libncursesw6`, `libtinfo6`, `ncurses-base`, `ncurses-bin` (`CVE-2025-69720`);
- systemd libraries: `libsystemd0`, `libudev1` (`CVE-2026-16742`);
- ACL library: `libacl1` (`CVE-2026-54369`);
- Perl base: `perl-base` (`CVE-2026-9538`).

Trivy's report gives no fixed version for these HIGH records in the installed Debian trixie package set. This does not establish that every vulnerable code path is reachable from ECC. It also does not justify deleting libraries blindly: SQLite is used by the application's documented local/test fallback, OpenSSL libraries support TLS/cryptographic operations, and util-linux/ncurses/systemd/ACL packages may be pulled transitively by the base image. A removal experiment must first establish package ownership and ELF/runtime dependencies, then run container startup, readiness, migration, PostgreSQL integration, MFA and backup tests. Keep the image unchanged until such a candidate passes those checks and a fresh scan.


### Container severity gate policy change

The Security Scan workflow now blocks HIGH and CRITICAL findings when Trivy reports a fixed version, for both API and frontend images. It also writes a per-image summary of HIGH/CRITICAL findings without a published fix to the GitHub Actions run summary, while retaining full JSON reports and SBOM artifacts. This replaces the previous CRITICAL-only blocking gate.

Unfixed HIGH/CRITICAL findings are not automatically accepted by a passing workflow. The security policy now requires each such finding to be remediated, shown not applicable with evidence, or formally risk-accepted before production release with rationale, compensating controls, owner and review/expiry date. A green workflow only means no known fixed HIGH/CRITICAL findings blocked the scanned images at that point in time; it is not production approval.

The policy/workflow change is newly committed and requires fresh CI/security validation on the resulting PR head. No conclusion about its success is made until those checks finish.


### Additional CI and build reproducibility findings

A follow-up review of the current PR branch found two reproducibility gaps that should remain visible rather than being hidden by the immutable action and image pins:

- The Python dependency audit job now pins the top-level scanner to `pip-audit==2.10.1` and prints `pip-audit --version` in the CI log. The version is verified against the official [PyPI release metadata](https://pypi.org/project/pip-audit/2.10.1/). This is only a partial mitigation: pip still resolves the scanner's transitive dependencies from the live index, and this install is not yet hash-locked. Before release, move the complete scanner dependency tree into a dedicated hash-locked CI tools lock file and install it with hash verification.
- The API Dockerfile pins its initial Python base image digest but runs `apt-get update && apt-get upgrade -y` against live Debian repositories. This intentionally picks up current security updates, but means identical source commits can produce different image contents over time. A production release process should use a controlled Debian snapshot or an explicitly refreshed base-image digest/package lock, then rebuild and scan on a scheduled cadence. Do not remove the security upgrade without replacing it with a controlled update mechanism.

These are reproducibility and supply-chain evidence gaps, not confirmed exploitable vulnerabilities. The current successful CI runs validate the tested builds only; they do not prove bit-for-bit reproducibility. Track both items before release hardening.

### Current-head verification: CI #900 and Security Scan #711

For the exact current PR #223 head `c508fdfbb6273f9e450dbae56945d7dc812de364`:

- [ECC CI #900](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46545347225) completed successfully.
- [Security Scan #711](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46545347245) completed successfully after the top-level `pip-audit==2.10.1` pin was added.
- Security artifact [15437688113](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46545347245) was downloaded and inspected directly. It is retained until 2026-12-31.
- API image: 226 OS-package vulnerability records: 53 HIGH, 79 MEDIUM, 81 LOW, 13 UNKNOWN. These correspond to 100 distinct CVE identifiers overall and 13 distinct HIGH CVE identifiers. Trivy reports no fixed version for any of the 53 HIGH package records in this scan.
- The 13 HIGH CVEs are: `CVE-2025-69720`, `CVE-2026-107494`, `CVE-2026-119373`, `CVE-2026-119374`, `CVE-2026-119379`, `CVE-2026-124709`, `CVE-2026-16742`, `CVE-2026-54369`, `CVE-2026-76642`, `CVE-2026-78408`, `CVE-2026-78409`, `CVE-2026-78410`, and `CVE-2026-9538`.
- API Python-package vulnerability result set is empty. The CycloneDX API SBOM contains 127 components; pip and setuptools are absent from the runtime SBOM. The frontend Trivy report contains no vulnerability records.
- The workflow's successful result is not a clean bill of health: the container policy blocks findings with a published fixed version and reports unfixed HIGH/CRITICAL separately. The 13 unresolved HIGH CVEs remain a production security-signoff blocker until applicability/reachability is assessed and each is remediated or formally risk-accepted.
- Both workflow-level concurrency groups are present in the exact current workflow files: obsolete in-progress runs for the same workflow/PR-ref are cancelled when a newer run starts.

This artifact inspection does not replace runtime exploitability analysis or external penetration testing. No independent review is claimed.

### Repository ruleset inspection: active protection, missing approval gate

The repository exposes an active ruleset named **Protect main** (ruleset ID `28054326`) targeting only `refs/heads/main`.

Confirmed configured protections:
- Deletion is blocked.
- Non-fast-forward updates are blocked.
- Pull requests are required.
- Stale approvals are dismissed on new pushes.
- Review-thread resolution is required.
- Strict required status checks are enabled.

The seven required contexts are `test`, `frontend-build`, `docker-build`, `shell-validation`, `Python dependency audit`, `Frontend dependency audit`, and `Container image vulnerability scan`.

**Confirmed configuration:** the ruleset sets `required_approving_review_count: 0`, has no required reviewers, and does not require code-owner review or approval of the last push. This matches the single-maintainer operating model and is not a release blocker. Strict required checks, PR requirement, deletion/non-fast-forward protection and thread resolution remain active. Maintainer self-review and exact-head checks are the compensating controls; do not claim independent human approval or independent security review.
