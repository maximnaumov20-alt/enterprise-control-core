# Dynamic application security testing

## OWASP ZAP Baseline

The `ECC ZAP Baseline` workflow runs on pull requests to `main`, pushes to `main`, and manual dispatch.

### Scope

- Starts the complete Compose application with synthetic, disposable CI credentials and an ephemeral PostgreSQL volume.
- Waits for the application health route before scanning.
- Runs ZAP Baseline against the frontend root and the API Swagger UI route.
- Uses spidering and passive response analysis. It does **not** run the active scanner or attempt exploit payloads.
- Disables automatic issue creation. Reports are attached to the workflow run as artifacts.
- Tears down the disposable Compose stack and its temporary volume even when a scan step fails.

The GitHub Action is pinned to commit `de8ad967d3548d44ef623df22cf95c3b0baf8b25` (release v0.15.0). The scanner container is pinned to immutable image-index digest `zaproxy/zap-stable@sha256:d0fa70b1d435b883ed66ab97f8b50a5406dc75e9fbaeef80a8884293c8f9437c`, also recorded in [CONTAINER-IMAGE-PINS.md](CONTAINER-IMAGE-PINS.md). Both references require periodic reviewed updates.

### Latest exact-head result

PR #223 head `5c8e361d57d1306107f30574c71e6880b746a14a`:

- [ECC CI #46904147254](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46904147254): success.
- [Security Scan #46904147234](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46904147234): success.
- [ZAP Baseline #46904147306](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46904147306): success.

The ZAP run completed both passive targets and uploaded its report artifacts. The preceding exact-head ZAP scan on `f40613997b79fc9b980af3f113b0fa59a2399379` reported:

- Frontend: 0 FAIL, 2 warning types, 66 PASS (cacheability and modern web application detection).
- Swagger UI: 0 FAIL, 4 warning types, 64 PASS (cacheability, `style-src 'unsafe-inline'`, timestamp disclosure in bundled Swagger UI JavaScript, and modern web application detection).

The latest run confirms successful scan completion, not the absence of warnings. Inspect its attached artifacts before changing the finding inventory.

### Initial rollout policy

ZAP findings are report-only (`fail_action: false`). This avoids treating untriaged scanner alerts as confirmed vulnerabilities or blocking every PR on false positives. Review each finding, verify whether it applies to ECC, and add narrowly scoped documented suppressions only when justified. A successful run confirms that scanning completed; it does not certify the application as vulnerability-free.

### Coverage limitations

- The baseline scan is unauthenticated. It does not exercise tenant-isolated authenticated API operations or MFA workflows.
- The API Swagger UI route is scanned as a web page; this is **not** an OpenAPI-driven API security test.
- Passive scanning cannot establish exploitability and does not replace code review, dependency/container scanning, authorization tests, or penetration testing.
- No production URL, account, secret, or production data is used.
- No active attack scan is enabled.

### Historical baseline

Run 6 completed against commit `8c784f90a5ea84542d0774bece0bc384282e4587`. Its findings are historical and must not be presented as the current baseline. Earlier run #14 and the scan on `f406139` are also historical; current branch status is tracked in [PROJECT-STATUS.md](PROJECT-STATUS.md).

### Next stages

1. Triage each distinct HIGH container CVE for package presence, applicability, reachability and available remediation.
2. Add a dedicated OpenAPI import/API scan against the disposable test stack with a defined safe request scope.
3. Add authenticated tenant-boundary coverage before considering any active scan.
4. Perform browser rendering and interaction checks for Swagger UI, then assess whether `style-src 'unsafe-inline'` can be removed.
5. Define a fail threshold based on confirmed findings and reviewed ZAP rule IDs.

See [the 2026-12-02 audit follow-up](audits/2026-12-02-follow-up.md) for reconciled PR state and remaining risks.
