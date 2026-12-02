# Dynamic application security testing

## OWASP ZAP Baseline

The `ECC ZAP Baseline` workflow runs on pull requests to `main`, pushes to `main`, and manual dispatch.

### Scope

- Starts the complete Compose application with synthetic, disposable CI credentials and an ephemeral PostgreSQL volume.
- Waits for the application health route before scanning.
- Runs the official ZAP Baseline action against the frontend root and the API Swagger UI route.
- Uses spidering and passive response analysis. It does **not** run the active scanner or attempt exploit payloads.
- Disables automatic issue creation. Reports are attached to the workflow run as artifacts.
- Tears down the disposable Compose stack and its temporary volume even when a scan step fails.

The GitHub Action is pinned to commit `de8ad967d3548d44ef623df22cf95c3b0baf8b25` (release v0.15.0). The scanner container is pinned to immutable image-index digest `zaproxy/zap-stable@sha256:d0fa70b1d435b883ed66ab97f8b50a5406dc75e9fbaeef80a8884293c8f9437c`, also recorded in [CONTAINER-IMAGE-PINS.md](CONTAINER-IMAGE-PINS.md). Both references require periodic reviewed updates.

### Initial rollout policy

ZAP findings are report-only initially (`fail_action: false`). This avoids treating untriaged scanner alerts as confirmed vulnerabilities or blocking every PR on false positives. Review each finding, verify whether it applies to ECC, and add narrowly scoped documented suppressions only when justified. A successful run confirms that scanning completed; it does not certify the application as vulnerability-free.

### Coverage limitations

- The baseline scan is unauthenticated. It does not exercise tenant-isolated authenticated API operations or MFA workflows.
- The API Swagger UI route is scanned as a web page; this is **not** an OpenAPI-driven API security test.
- Passive scanning cannot establish exploitability and does not replace code review, dependency/container scanning, authorization tests, or penetration testing.
- No production URL, account, secret, or production data is used.
- No active attack scan is enabled.

### Historical baseline run 6

Run 6 completed against commit `8c784f90a5ea84542d0774bece0bc384282e4587` on the disposable CI stack:

- Frontend: 0 High, 0 Medium, 2 Low, 2 Informational.
- Swagger UI: 0 High, 4 Medium, 3 Low, 2 Informational.
- Findings included missing COEP/COOP headers, missing `form-action`, `unsafe-inline` in Swagger script/style CSP, and missing SRI on CDN assets.

These results are historical and must not be presented as the current baseline.

### Current PR #223 exact-head result

PR #223 head `e559a05b7a674dc88e4692405e71bdb72a880ffc` was scanned in [ZAP Baseline run #14](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46686326759), which completed successfully:

- Frontend: 0 FAIL, 2 warning types, 66 PASS.
- Swagger UI: 0 FAIL, 4 warning types, 64 PASS.
- The previous `script-src unsafe-inline` and COEP findings are no longer reported.
- A docs warning for `style-src unsafe-inline` remains.

The current docs route serves Swagger UI assets and its initializer from same-origin paths. The script policy uses `script-src 'self'`; the remaining inline-style allowance is temporary pending browser compatibility validation. Do not describe the docs CSP as fully strict.

This is a report-only scan. The successful workflow status does not mean all warnings are fixed or all security risks are resolved. No browser-based Swagger UI interaction test is confirmed.

### Previous exact-head CI evidence

The results above apply to the stated historical PR head, not to `main`. PR #223 remains open and unmerged.

### Container scan context

An earlier API container report contained 53 HIGH OS-package records across 13 distinct HIGH CVE IDs. These are image-level scanner records, not 53 confirmed exploitable ECC defects. Applicability and runtime reachability remain to be established. In that scan the frontend image had no vulnerability records and the Python package result set was empty. Preserve full JSON reports and SBOM artifacts for package-level triage.

### Next stages

1. Triage each distinct HIGH CVE for package presence, applicability, reachability and available remediation.
2. Add a dedicated OpenAPI import/API scan against the disposable test stack with a defined safe request scope.
3. Add authenticated tenant-boundary coverage before considering any active scan.
4. Perform browser rendering and interaction checks for Swagger UI, then assess whether `style-src 'unsafe-inline'` can be removed.
5. Pin the ZAP container image by immutable digest.
6. Only then define a fail threshold based on confirmed findings and reviewed ZAP rule IDs.

See [the 2026-12-02 audit follow-up](audits/2026-12-02-follow-up.md) for reconciled PR state and remaining risks.


### Latest PR #223 exact-head evidence: 2026-12-02

Head: `f40613997b79fc9b980af3f113b0fa59a2399379`.

- [ECC CI run #46901594518](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46901594518): success. Backend tests, frontend build, shell validation, Docker build and PostgreSQL Compose smoke test passed.
- [Security Scan run #46901592713](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46901592713): success. Python and frontend dependency audits and container vulnerability scan passed.
- [ZAP Baseline run #46901592621](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46901592621): success. Frontend: **0 FAIL, 2 warning types, 66 PASS** (cacheability and modern web application detection). Swagger UI: **0 FAIL, 4 warning types, 64 PASS** (cacheability, `style-src 'unsafe-inline'`, Unix timestamp disclosure in bundled Swagger UI JavaScript, and modern web application detection).

The scans remain unauthenticated, passive and report-only. No OpenAPI import, authenticated tenant-boundary test, MFA flow, or active scan is performed. These results apply to PR #223 only; they do not represent merged `main` or production certification.
