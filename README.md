# PhishGuard AI
**AWS Serverless Phishing and Scam Detection System**

An academic security-awareness dashboard for offline analysis of suspicious URLs, emails and messages. Its transparent heuristic rules score distinct warning signs from 0–100; it never visits submitted URLs, executes content, or stores original submissions.

## Run on Windows (no AWS account required)
1. Extract the ZIP to a folder and open `PhishGuard-AI` in VS Code.
2. Ensure Python 3.10+ is installed; Python 3.12 is recommended.
3. Double-click **start.bat**, or open the folder in a PowerShell terminal and run:
   ```powershell
   python local_server.py --open
   ```
4. Open the printed URL, normally http://127.0.0.1:8080. Keep the terminal running. Stop with Ctrl+C.
   If port 8080 is busy, the server automatically chooses a free loopback port. You may use `--port 8090` to choose one manually.

No pip dependencies, Docker, credentials, Node.js, or paid services are needed locally. The optional browser tests require Playwright and Chromium.

## Features
- Dashboard, URL, email and scam/SMS scanners, recent history, analytics and settings.
- Score bands: 0–29 LOW INDICATORS; 30–59 SUSPICIOUS; 60–100 HIGH RISK.
- Distinct matched indicators, weights, explanations, advice and JSON download.
- SQLite metadata-only history, 30-day logical retention, and simulated opt-in high-risk notifications.
- Responsive dark interface and safe DOM text rendering.
- AWS SAM infrastructure for Lambda, HTTP API, Cognito JWT, DynamoDB, optional SNS, CloudWatch, private S3 and CloudFront OAC.



## Application Screenshots

### 1. Cybersecurity Dashboard

![Dashboard](./screenshots/Dashboard.png)

### 2. URL Risk Scanner

![URL Scanner](./screenshots/URL-Scanner.png)

### 3. Phishing Email Scanner

![Email Scanner](./screenshots/Email-scanner.png)

### 4. Scam Message Detection

![Scam Scanner](./screenshots/scam-scanner.png)

### 5. Scan History

![Scan History](./screenshots/Scan-History.png)

### 6. Security Analytics

![Analytics](./screenshots/Analytics.png)



## Structure
```
backend/          shared router, models, config, engine, Lambda adapter
  repositories/ SQLite and DynamoDB implementations
  services/     scanner orchestration and notifications
frontend/         HTML, CSS, JS, config and local icon
tests/            unit, integration and optional Playwright tests
scripts/          Windows deploy, cleanup and validation scripts
docs/             project report, architecture, demo, viva and test report
local_server.py   localhost-only Python server
template.yaml     AWS SAM / CloudFormation
start.bat         Windows startup
```

## Testing
```powershell
python -m unittest discover -v
python -m compileall -q backend local_server.py
node --check frontend/app.js
```
Node is optional, used only for syntax checking. To enable browser testing:
```powershell
python -m pip install playwright
python -m playwright install chromium
$env:SCREENSHOT_DIR="docs/screenshots"
python -m unittest tests.test_e2e -v
```
Set `CHROMIUM_PATH` only if using a separately installed Chromium executable. The tests use isolated temporary databases.

## API
Responses have `{"ok":true,"data":...}` or `{"ok":false,"error":"..."}`. Cloud routes require a valid Cognito access token; local routes are loopback-only. Request body limit: 65,536 bytes. Content limit: 12,000 characters; optional email subject: 300.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /health | Storage-backed connection status |
| POST | /scan | Analyze and save metadata |
| GET | /history | Up to 200 newest unexpired records |
| GET | /analytics | Recent metrics, up to 500 records |

Example:
```json
{"type":"email","subject":"Account notice","content":"Urgent! Send your password and OTP.","notify":true}
```
Valid types: url, email, message. Responses contain score, classification, indicators, recommendations, scan ID, timestamps and notification result. Relevant statuses: 200, 400, 401, 403 (local origin denied), 404, 413, 500, 503. API Gateway may also return 429.

## AWS deployment
Read [docs/AWS_Deployment_Guide.md](docs/AWS_Deployment_Guide.md). Do not deploy automatically: AWS charges may apply. The scripts and template are prepared for validation and deployment, not verified against a real AWS account. Cognito is an extra security component for authenticated cloud mode.

## Limitations and troubleshooting
- This is a rule-based prototype, not a trained model; scores are not probabilities and low scores are not safety guarantees.
- No DNS/WHOIS, live URL reputation, attachment inspection, sender authentication analysis, or browsing.
- Rules focus on English text; false positives and false negatives are expected.
- SQLite excludes expired records and deletes them on future scans. Database files are not secure-erased. Local history is shared by the device user; do not expose the local server to a network. Cloud history is isolated by Cognito subject ID.
- Reports are JSON and include analysis, not original submitted content.
- Browser verification requires a working Chromium executable. The current test environment lacks one; see the test report.
- If connection fails, keep the terminal open, use the exact printed localhost URL, and reload. If storage fails, confirm the folder is writable. If API config was modified, restore `frontend/config.js` to local mode.
