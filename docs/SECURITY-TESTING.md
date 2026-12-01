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

The API docs route now serves a small HTML shell that loads the pinned Swagger UI bundle and CSS from same-origin paths. Its initializer is a separate same-origin JavaScript response at `/docs/swagger-initializer.js`; the HTML contains no inline script block. The Nginx docs policy therefore uses `script-src 'self'` without `unsafe-inline`. The docs route also receives the same-origin COOP and COEP headers as the SPA.

The docs CSP still allows `unsafe-inline` for styles. This is intentionally retained until a real browser compatibility check confirms that the Swagger UI bundle renders and remains usable without inline style permission. Do not describe the docs CSP as fully strict until that test is complete.

#### Exact-head baseline before the external-initializer change

The report-only [ZAP Baseline run 46556171183](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46556171183) completed on commit `a00a2a591e681e85ee1dd55d3a9931cdc45d656b`:

- Frontend: 0 FAIL, 2 new warning types (storable/cacheable content and modern web application), 66 PASS.
- Swagger UI: 0 FAIL, 5 new warning types. The actionable items were `CSP: script-src unsafe-inline` and missing/invalid `Cross-Origin-Embedder-Policy`; other warnings covered cacheability, timestamp disclosure and modern web application detection.
- The ZAP Sub Resource Integrity check (rule 90003) passed for both targets. The report no longer identified missing SRI on the Swagger UI resources after the assets were moved to same-origin paths.

ZAP is configured with `fail_action: false`; a successful run means the passive scan completed, not that all warnings are resolved. The external-initializer and docs COEP changes above require fresh exact-head CI, security and ZAP results. No browser-based Swagger UI interaction test has yet been performed.

### Container scan context

The API container report from the earlier security scan contained 53 HIGH OS-package records across 13 distinct HIGH CVE IDs. These are image-level scanner records, not 53 confirmed exploitable ECC defects. Applicability and runtime reachability remain to be established. The frontend image report had no vulnerability records, and the Python package result set was empty in that scan. Preserve the full JSON reports and SBOM artifacts for package-level triage.

### Next stages

1. Re-run ZAP on the latest PR head and verify the newly added frontend cross-origin headers and docs `form-action` directive.
2. Remove Swagger UI's external CDN dependency and inline bootstrap/style allowances, with tests.
3. Add a dedicated OpenAPI import/API scan against this disposable test stack with a defined safe request scope.
4. Add authenticated tenant-boundary coverage before considering any active scan.
5. Only then define a fail threshold based on confirmed findings and reviewed ZAP rule IDs.
