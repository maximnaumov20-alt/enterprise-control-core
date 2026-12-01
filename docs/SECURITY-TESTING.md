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

The GitHub Action is pinned to commit `de8ad967d3548d44ef623df22cf95c3b0baf8b25` (release v0.15.0). The official ZAP container currently uses the upstream `ghcr.io/zaproxy/zaproxy:stable` tag, which is intentionally updated by the ZAP project; unlike the action code, that image tag is mutable. Review the image digest and scanner release when tightening supply-chain reproducibility.

### Initial rollout policy

ZAP findings are report-only initially (`fail_action: false`). This avoids treating untriaged scanner alerts as confirmed vulnerabilities or blocking every PR on false positives. Review each finding, verify whether it applies to ECC, and add narrowly scoped documented suppressions only when justified. After a stable baseline is established, promote confirmed, actionable findings to a CI gate.

### Coverage limitations

- The baseline scan is unauthenticated. It does not exercise tenant-isolated authenticated API operations or MFA workflows.
- The API Swagger UI route is scanned as a web page; this is **not** an OpenAPI-driven API security test.
- Passive scanning cannot establish exploitability and does not replace code review, dependency/container scanning, authorization tests, or penetration testing.
- No production URL, account, secret, or production data is used.
- A green workflow means the scan completed; it does not mean the application is vulnerability-free.

### Next stages

1. Triage the first frontend and Swagger UI reports; fix confirmed security-header, cookie, caching, and information-disclosure issues.
2. Add a dedicated OpenAPI import/API scan against this disposable test stack after defining safe test credentials and request scope.
3. Add authenticated tenant-boundary coverage before considering any active scan.
4. Only then define a fail threshold based on confirmed findings and reviewed ZAP rule IDs.
