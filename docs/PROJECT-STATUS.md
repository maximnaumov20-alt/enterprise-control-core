# ECC project status

**Updated:** 2026-11-30 (full technical audit)  
**Repository:** `maximnaumov20-alt/enterprise-control-core`  
**Audited main:** `3843a8db66e8c62f0ed4d1b375950982a70a21c8`

## Current baseline

- Main is protected according to the GitHub branches API.
- ECC CI: [success](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46357530703).
- ECC Security Scan: [success](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46357530754).
- Safe merged branch cleanup: [success](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46357530729).
- No production deployment, independent penetration test or production-data validation is claimed.
- Full audit: [2026-11-30](audits/2026-11-30-full-audit.md).

## Repository hygiene

- 30 branch refs are currently visible: main, 10 open-PR heads and 19 other refs.
- 10 open PRs: #164, #160, #157, #155, #154, #153, #148, #138, #137 and #136.
- PR #164 contains additional exact-SHA and replacement-PR checks for retiring superseded source branches. It is open and its CI/Security checks pass.
- The cleanup workflow on main completed successfully. Do not infer the exact deletion count without the run summary.

## Product baseline

Main currently contains:
- FastAPI backend and React/TypeScript frontend;
- PostgreSQL, SQLAlchemy and 13 Alembic migrations through `0013_auth_sessions`;
- authentication, admin/editor/viewer authorization, tenant-scoped business APIs;
- assets, software licences, employees, departments and maintenance requests;
- persisted login sessions, session revocation and basic audit events;
- Docker Compose, Nginx gateway, Redis-backed login rate limiting;
- CI, dependency/container scans, provisional image SBOMs and backup/restore tooling.

MFA implementation, encrypted TOTP storage, recovery codes, replay protection, browser E2E and PostgreSQL MFA concurrency coverage are in open PR #148, not in main. Latest discovered checks on that PR head all pass, but the code still requires review and integration.

## Open pull-request queue

| PR | Scope | Latest observed checks |
|---|---|---|
| [#164](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/164) | Safe cleanup of superseded source branches | ECC CI and Security Scan: success |
| [#160](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/160) | Consolidated frontend stack upgrades | ECC CI and Security Scan: success |
| [#157](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/157) | Compatible Python dependency updates | ECC CI and Security Scan: success |
| [#155](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/155) | GitHub Actions and lockfile verification | Lock verification, ECC CI and Security Scan: success |
| [#154](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/154) | S3 recovery-evidence retrieval | ECC CI and Security Scan: success |
| [#153](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/153) | Expired in-memory rate-limit bucket cleanup | ECC CI and Security Scan: success |
| [#148](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/148) | Consolidated MFA/auth hardening/audit stack | ECC CI, Security Scan, browser E2E and PostgreSQL concurrency: success |
| [#138](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/138) | Session ownership and revocation tests | ECC CI and Security Scan: success |
| [#137](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/137) | CSP and browser security headers | ECC CI and Security Scan: success |
| [#136](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/136) | Governance, audit and project-status documentation | ECC CI and Security Scan: success on observed head; new audit report added in this PR |

Checks refer to the observed head SHAs, not a claim that PRs are merged or production-approved. Most open PR heads are two commits behind current main and need updating before merge if strict up-to-date rules are enforced. PR #148 has a particularly large history/diff and requires a careful final review.

## Main protection

The branches API returns `protected: true` for `main`. The detailed live ruleset endpoint was not readable through the connected integration during the 2026-11-30 audit, so the exact required checks and approval policy are not re-certified here. See [repository hardening notes](GITHUB-REPOSITORY-HARDENING.md) for the latest recorded ruleset configuration.

## Release blockers

- Independent security review and penetration testing.
- MFA reviewed, merged and validated on main.
- Live off-host backup/restore and encryption-key recovery drill; measured RPO/RTO.
- Final legal review of ownership, Community/Commercial licence and third-party dependency/assets provenance.
- Release SBOM and third-party notices for exact shipped artefacts.
- Main-branch browser E2E and operational acceptance.

## Readiness

**Estimated commercial-MVP readiness: 45–50% (qualitative estimate).** ECC has a substantial feature and CI foundation, but remains unsuitable for sensitive or business-critical production data until the release blockers are closed.
