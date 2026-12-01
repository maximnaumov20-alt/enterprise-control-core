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

The GitHub Action is pinned to commit `de8ad967d3548d44ef623df22cf95c3b0baf8b25` (release v0.15.0). The official ZAP container currently uses the upstream `ghcr.io/zaproxy/zaproxy:stable` tag, which is mutable. Pinning the scanner image digest remains a supply-chain hardening item.

### Initial rollout policy

ZAP findings are report-only initially (`fail_action: false`). This avoids treating untriaged scanner alerts as confirmed vulnerabilities or blocking every PR on false positives. Review each finding, verify whether it applies to ECC, and add narrowly scoped documented suppressions only when justified. After a stable baseline is established, promote confirmed, actionable findings to a CI gate.

### Coverage limitations

- The baseline scan is unauthenticated. It does not exercise tenant-isolated authenticated API operations or MFA workflows.
- The API Swagger UI route is scanned as a web page; this is **not** an OpenAPI-driven API security test.
- Passive scanning cannot establish exploitability and does not replace code review, dependency/container scanning, authorization tests, or penetration testing.
- No production URL, account, secret, or production data is used.
- A green workflow means the scan completed; it does not mean the application is vulnerability-free.

### Baseline run 6 triage (2026-12-01)

Run 6 completed successfully against commit `8c784f90a5ea84542d0774bece0bc384282e4587` on the disposable CI stack:

- Frontend: 0 High, 0 Medium, 2 Low, 2 Informational.
- Swagger UI: 0 High, 4 Medium, 3 Low, 2 Informational.
- The frontend Low findings were missing `Cross-Origin-Embedder-Policy` and `Cross-Origin-Opener-Policy` headers.
- The Swagger UI Medium findings were missing a CSP directive with no fallback (`form-action`), `unsafe-inline` in `script-src`, `unsafe-inline` in `style-src`, and missing SRI on the two jsDelivr assets.
- The Swagger UI Low findings included third-party JavaScript inclusion and the two cross-origin policy headers.

The next PR commit added `Cross-Origin-Opener-Policy: same-origin` and `Cross-Origin-Embedder-Policy: require-corp` to the SPA route, and explicitly set `form-action 'none'` on `/docs`. A fresh exact-head ZAP run is still required before considering those alerts resolved.

### Swagger UI hardening

FastAPI's default Swagger UI HTML emits inline bootstrap code and references versioned JavaScript/CSS assets on jsDelivr. The current docs-only CSP therefore still permits inline scripts/styles and jsDelivr, while the SPA policy remains self-only. This is a compatibility compromise, not the desired final policy.

The PR branch now disables FastAPI's built-in docs route and serves Swagger UI HTML with same-origin asset URLs. The frontend image build fetches the exact `swagger-ui-dist@5.36.0` release and copies its distribution into the Nginx document root; `/swagger-ui/` is served locally. The docs CSP no longer allows jsDelivr. A regression test asserts that the rendered HTML references local JS, CSS and favicon paths and contains no jsDelivr URL.

The docs policy still permits `unsafe-inline` for script and style because FastAPI's generated Swagger bootstrap is inline. This leaves two CSP hardening alerts expected until a nonce-based initialization (and browser compatibility check) is implemented. The new asset packaging, API HTML route and Nginx static path have not yet been validated by an exact-head CI/Docker/ZAP run. Do not mark the remaining Medium alerts as resolved until those checks produce a fresh report.

### Container scan context

The API container report from the earlier security scan contained 53 HIGH OS-package records across 13 distinct HIGH CVE IDs. These are image-level scanner records, not 53 confirmed exploitable ECC defects. Applicability and runtime reachability remain to be established. The frontend image report had no vulnerability records, and the Python package result set was empty in that scan. Preserve the full JSON reports and SBOM artifacts for package-level triage.

### Next stages

1. Re-run ZAP on the latest PR head and verify the newly added frontend cross-origin headers and docs `form-action` directive.
2. Remove Swagger UI's external CDN dependency and inline bootstrap/style allowances, with tests.
3. Add a dedicated OpenAPI import/API scan against this disposable test stack with a defined safe request scope.
4. Add authenticated tenant-boundary coverage before considering any active scan.
5. Only then define a fail threshold based on confirmed findings and reviewed ZAP rule IDs.
