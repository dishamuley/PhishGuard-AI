# Verification report
Execution environment: Linux workspace, Python 3.12.16, Node.js 24.24.0.

## Actual automated run
Command: `CHROMIUM_PATH=/usr/bin/chromium python -m unittest discover -v`

| Test category | Passed |
|---|---:|
| Detection engine | 20 |
| Common API and Lambda adapter | 18 |
| Database (SQLite and mocked DynamoDB) | 9 |
| Notifications (including mocked SNS) | 7 |
| Loopback HTTP integration | 7 |
| Frontend static contract | 4 |
| **Total individual tests executed and passed** | **65** |
| Failed | **0** |

The browser test class was skipped (one unittest class skip; two browser test methods not executed). Playwright was importable, but the system Chromium launcher referred to a missing browser executable. The independent browser environment also could not reach the loopback server. No fabricated screenshot was created. Browser interaction, layout, loading state, actual download and visual verification must still be performed on a machine with Chromium. See README for commands.

The complete test runner log is `test-run.log`. Synthetic error paths generated expected safe error messages during tests.

## Actual local live verification
The server started on http://127.0.0.1:8080 in the execution environment; GET /health returned healthy and GET / returned HTTP 200. Three direct HTTP test scans were executed:
| Category | Risk score | Classification | Notification |
|---|---:|---|---|
| URL (benign synthetic) | 0 | LOW INDICATORS | Not sent |
| Email (synthetic urgency and credential request) | 90 | HIGH RISK | Simulated |
| Message (synthetic prize and payment request) | 75 | HIGH RISK | Simulated |

GET /history returned 3 records; GET /analytics returned total 3, two high-risk and one low-indicator scans, one of each category, average score 55.0. Those verification records are intentionally excluded from the downloadable clean package. The integration tests separately verify persistence using temporary storage.

## Build and static verification
- Python compileall: pass.
- JavaScript Node syntax: pass.
- HTML static asset and ID/reference checks: pass.
- YAML parsed via PyYAML custom intrinsic-tag parser, required SAM/AWS resource types and four API routes present.
- AWS SAM CLI, AWS CLI, PowerShell and real AWS account not available; no SAM lint/build, PowerShell execution, real Cognito, SNS delivery, DynamoDB, API Gateway, S3 or CloudFront deployment verified.
- Local mode requires no dependencies beyond Python standard library.
- No live cloud resources or chargeable AWS services were created.

## Remaining limitations
The application is locally implemented and its backend verified, but full browser end-to-end acceptance and cloud deployment remain unverified. No claim of trained AI accuracy, empirical calibration, guaranteed detection, or production readiness is made.
