# ECC status refresh after PR #198

- Date: 2026-11-30
- Repository: `maximnaumov20-alt/enterprise-control-core`
- Main commit at audit snapshot: `070a537c81847c9cba9d1bc3c08b86c34dc1b703`
- PR: [#198](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/198)
- Scope: GitHub metadata, PR head/base, workflow runs/check-runs, current status/roadmap/security documentation and selected authentication source.
- Limitations: this is a repository and CI status refresh, not a full dynamic test, penetration test, production deployment review or independent security assessment.

## Confirmed changes

PR #198 merged recovery-code primitives:
- generate unique 128-bit recovery codes;
- normalize and validate submitted code format;
- hash using pwdlib's recommended Argon2 configuration;
- verify hashes and fail closed for malformed values;
- unit tests cover generation, uniqueness, formatting, normalization, hashing, verification and invalid inputs.

Merge commit: `070a537c81847c9cba9d1bc3c08b86c34dc1b703`.

Validation on PR head `2143fdeab63695f46da31de6503bf8ac1bb27544`:
- ECC CI run #792: all seven required checks passed.
- ECC Security Scan run #602: Python dependency audit, frontend dependency audit and container vulnerability scan passed.
- `archive-recovery-evidence` was skipped and is not a required check.

## Important boundaries

PR #198 does not:
- issue recovery codes to users;
- persist recovery-code hashes;
- atomically consume a matched recovery-code row;
- add MFA to the login endpoint;
- delay AuthSession creation until the second factor succeeds;
- add account-level MFA throttling.

The existing login endpoint still creates a persisted session immediately after password verification. Therefore MFA is not enabled as a complete login control.

## Confirmed documentation drift

Before this refresh, `docs/PROJECT-STATUS.md` still reported main at PR #195, zero open PRs and described recovery-code primitives as entirely outstanding. It also used a stale audit link. The roadmap and security policy likewise needed to distinguish recovery-code primitives from lifecycle integration.

## Remaining high-priority work

1. Implement safe recovery-code issuance: display plaintext once, persist only Argon2 hashes, never log plaintext.
2. Implement verification against stored hashes and atomically consume the matching tenant-scoped row in the same transaction.
3. Add account-level MFA throttling through shared Redis, with explicit fail-closed behavior and anti-enumeration handling.
4. Implement enrollment and login challenge lifecycle; do not create AuthSession or issue JWT until the second factor or valid recovery code succeeds.
5. Add end-to-end tests for MFA-enabled/disabled users, challenge expiry, replay, recovery single-use, tenant isolation, throttling and session issuance.
6. Review and test backup encryption defaults and run a restore drill on isolated infrastructure.
7. Extract useful changes from the closed legacy PR #148 archive before considering branch deletion.

## Branch hygiene

The PR #198 source branch is merged. It is eligible for cleanup only after confirming its exact remote head remains `2143fdeab63695f46da31de6503bf8ac1bb27544` and that no open PR references it. The archived `audit/2026-11-27-followup` branch is not eligible: it contains potentially useful code and a conflicting legacy migration. No branch deletion was performed as part of this refresh.

## Conclusion

The recovery-code cryptographic primitives are now in main and their required CI/security checks passed. MFA remains incomplete and must not be described as enabled or production-ready.