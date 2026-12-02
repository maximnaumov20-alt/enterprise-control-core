# ECC project status

**Updated:** 2026-12-02  
**Repository:** maximnaumov20-alt/enterprise-control-core  
**Current main:** `cdaeeb6b86b929e4cfdb0a259840a3a4e430dbab` (PR #216)  
**Latest audit:** [Audit follow-up, 2026-12-02](audits/2026-12-02-follow-up.md)  
**Baseline audit:** [Full technical audit, 2026-12-01](audits/2026-12-01-full-audit.md)

## Verified repository baseline

- PR #212 is merged. Its tenant-scoped SHA-256 audit hash-chain implementation and migration are in `main`.
- PR #211 added a PostgreSQL encrypted backup/restore drill using isolated temporary databases and synthetic data; it passed CI before merge.
- PR #207 added PostgreSQL concurrency regressions for TOTP replay-counter consumption, login-challenge consumption, recovery-code consumption and concurrent recovery-code replacement.
- MFA enrollment, second-factor login, recovery-code lifecycle, account-scoped throttling, session invalidation and frontend controls are implemented. PostgreSQL MFA API end-to-end coverage was added in PR #209.
- PRs #213–#216 added documentation follow-up, password-authentication audit events, user role/activation audit events and persisted session revocation on password change/deactivation.
- PR #148's archival branch remains intentionally preserved because it contains useful legacy work and a conflicting migration. Do not merge it wholesale.
- The core CI and security checks are `test`, `frontend-build`, `docker-build`, `shell-validation`, `Python dependency audit`, `Frontend dependency audit`, and `Container image vulnerability scan`. Passive ZAP Baseline is a separate workflow and is report-only.

## Open pull requests (not part of main)

### PR #222 - MFA audit rollback regression tests

Head: `0ac49c7faec799d357f0aae3a661b0d18cc7323d`.

Adds test-only coverage for rollback when audit persistence fails during MFA disablement, enrollment confirmation and recovery-code regeneration. ECC CI #904 and Security Scan #715 previously passed on this exact head. The tests model request-session teardown but are not a full HTTP dependency-boundary test.

### PR #223 - audit and security hardening

Head: `5c8e361d57d1306107f30574c71e6880b746a14a`.

Contains password-login IP/account throttling, immutable GitHub Action and container-image references, SBOM/vulnerability artifacts, passive ZAP Baseline, local Swagger UI assets, bounded-memory audit-chain verification, tenant/role regression tests, and Compose container hardening (`no-new-privileges`; capability drops for API/migrate/bootstrap-admin). Follow-up documentation commits reconcile project status, roadmap, security policy, DAST coverage and the documentation index. The latest exact-head validation is recorded below.

Exact-head results:
- [ECC CI #46904147254](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46904147254): success. Backend tests, shell validation, frontend build, Docker build and PostgreSQL Compose smoke test passed.
- [Security Scan #46904147234](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46904147234): success. Python/frontend dependency audits and container vulnerability scan passed; SBOM and vulnerability evidence were published.
- [ZAP Baseline #46904147306](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46904147306): success. Passive scans completed on frontend and Swagger UI; see the audit follow-up and DAST coverage document for warning breakdown. Warnings include cacheability, modern-app detection, `style-src 'unsafe-inline'`, and timestamp disclosure. Passive, unauthenticated, report-only.

ZAP remains unauthenticated, passive and report-only. Its current run reported 0 FAIL for both targets; Swagger UI still has a `style-src unsafe-inline` warning. See [DAST coverage and limitations](SECURITY-TESTING.md).

Both PRs remain open and unmerged. PR #223's latest exact-head results above apply only to its branch. Do not treat its changes as part of main until merged.

## Audit integrity status

Audit events are chained independently per organization. Each event hash covers the normalized timestamp, actor, action, entity reference, details and previous event hash. Existing rows are backfilled by migration `0017_audit_event_hash_chain`. The integrity endpoint reports the first invalid event in the authenticated administrator's tenant.

This is tamper-evident, not tamper-proof. A database owner or attacker with sufficient write privileges can rewrite the complete chain. Independent immutable anchoring of chain-head hashes is still required for stronger evidence. SQLite does not provide PostgreSQL-style row-level locking; concurrent multi-writer production use must be validated on the selected database engine.

## Remaining release risks

- Earlier Trivy evidence contained 53 HIGH OS-package records across 13 distinct CVE IDs. Applicability and reachability are not established; these are not confirmed exploitable ECC defects.
- API image package upgrades use live distribution repositories, so identical source may not yield identical images.
- `pip-audit` is pinned at top level, but transitive scanner-tool dependencies are not hash-locked.
- Live S3 IAM/retention, immutable off-host backup storage, independent key escrow, scheduled real-host operations and measured RPO/RTO are not confirmed.
- Production key provisioning, rotation and recovery procedures need an operational runbook and rehearsal.
- HTTPS edge configuration, secrets management, network policy, monitoring, alerting and incident procedures need environment-specific validation.
- No independent penetration test or external security assessment is confirmed. This is a limitation, not a pending approval requirement.
- `backend/app/main.py` remains large; split incrementally with behavior-preserving tests.
- Frontend behavioral/accessibility coverage remains incomplete.
- Final software licence/IP terms and verified third-party notices/provenance remain unfinished; no root `LICENSE` was confirmed on main.
- Private vulnerability disclosure configuration has not been confirmed.
- Auth throttling account-lockout/DoS trade-offs and multi-worker behavior remain unverified.
- ZAP does not yet test authenticated tenant boundaries or import the OpenAPI definition for API scanning.

## CI and governance

The active `Protect main` ruleset has zero required approving reviews, strict required status checks, PR requirement, deletion/non-fast-forward protection and review-thread resolution. This matches the single-maintainer operating model. Independent approval is unavailable and is not a pending requirement. Maintainer self-review, exact-head CI and explicit risk tracking are the applicable controls.

No numeric readiness percentage is assigned. ECC is not production-ready.

## Branch hygiene

The PR #148 archive branch is intentionally retained for selective extraction only. Merged source branches may remain remotely because the available GitHub connector does not expose a branch-delete operation. Do not delete the archive or any branch without exact-SHA, open-PR and dependency checks.


## Documentation maintenance

The canonical documentation index is [docs/README.md](README.md). Historical audit reports are retained as point-in-time records; the project status page and latest audit follow-up identify the current branch head and validation evidence. Do not use an older audit snapshot as the live project status.
