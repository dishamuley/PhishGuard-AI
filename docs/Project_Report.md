# PhishGuard AI
## AWS Serverless Phishing and Scam Detection System
Academic Final-Year Cloud Computing Project

### Abstract
Phishing and scams exploit users with suspicious links, credential requests, fraudulent rewards and urgency. PhishGuard AI is a rule-based security-awareness application that analyzes URLs, emails and SMS/chat text without fetching links. It assigns a transparent indicator score, displays matched rules and recommended actions, saves metadata, and produces analytics. The localhost mode uses Python and SQLite. The proposed AWS mode uses authenticated API Gateway and Lambda, DynamoDB, optional SNS and a private S3/CloudFront frontend. This prototype is not a trained AI model and cannot establish that content is safe.

### 1. Introduction and problem statement
Users frequently encounter unexpected links and messages and need an understandable way to recognize potential social engineering. Manually inspecting content can be difficult. A tool that opens suspicious links can introduce further risk. The project therefore provides offline string analysis, clear explanations, and local-first usability without subscriptions.

### 2. Objectives and scope
- Provide URL, email and message analysis with input validation.
- Explain scores through distinct weighted indicators and recommendations.
- Keep metadata-only history and real analytics.
- Support offline use without an AWS account, and prepare serverless AWS infrastructure.
- Avoid executing or contacting submitted content.
Excluded: live reputation, binary attachments, automatic message interception, guaranteed fraud detection and validated ML prediction.

### 3. Existing system and proposed solution
Existing approaches include manual inspection, reputation services, spam filters and machine-learning classifiers. Reputation lookup and cloud APIs may introduce network dependencies, while opaque classifiers may not explain results. The proposed system is a lightweight local-first rules engine with a consistent API, explainability and optional cloud deployment.

### 4. Requirements
Hardware: a standard personal computer. Software: Python 3.10+, modern browser, optional VS Code. No local paid dependencies. Cloud mode additionally requires AWS CLI, SAM CLI, an authorized account and billing readiness.

### 5. Architecture and data flow
See Architecture.md for complete diagrams. Browser -> API router -> validation -> rule engine -> metadata repository -> notification -> response. Local uses loopback HTTP and SQLite. Cloud uses S3/CloudFront OAC, Cognito, API Gateway JWT authorizer, Lambda, DynamoDB, optional SNS and CloudWatch.

### 6. Detection methodology and algorithm
Parse input and validate requested category. URL rules inspect scheme, hostname, length, account terms, shortening service, user information, hostname labels and encoding. Text rules match urgency, suspension, credential/OTP requests, prizes, payment, gift cards, and attachment prompts. Extract explicit HTTP(S)/www links for the same offline URL analysis. Each rule contributes once per scan.
```
flags = distinct matches
score = min(100, sum(weight for flag in flags))
classification = HIGH RISK if score >= 60
                 SUSPICIOUS if score >= 30
                 LOW INDICATORS otherwise
```
| Indicator | Weight |
|---|---:|
| HTTP | 15 |
| IP hostname | 25 |
| Long URL | 10 |
| Account-related URL terminology | 15 |
| Shortening service | 20 |
| URL user information | 25 |
| Many subdomains | 10 |
| Encoded or internationalized hostname | 20 |
| Malformed URL | 30 |
| Urgency | 15 |
| Account suspension | 20 |
| Password/credential request | 25 |
| OTP/PIN request | 30 |
| Prize claim | 25 |
| Payment request | 20 |
| Gift cards | 30 |
| Attachment prompt | 15 |

Weights are engineering choices, not empirically calibrated probabilities. Rules may produce false positives or false negatives.

### 7. Modules and database design
Frontend: responsive navigation, forms, result gauge, history, charts, settings and JSON download. API router: uniform response envelope, statuses and validation. Engine: pure string logic. Service: generate UUID and timestamps, save metadata, send non-blocking notification. Repository: parameterized SQLite or owner-scoped DynamoDB. Store scan_id, category, risk_score, classification, timestamp and expires_at, plus owner key and cloud sort key. Retention is 30 days; expired data is filtered.

### 8. Implementation and security
The local server binds only to 127.0.0.1 and rejects cross-origin requests/invalid Host. HTML and JS use a restricted CSP, safe DOM rendering and no remote assets. Cloud uses JWT authentication, per-user keys, throttling, restricted CORS, private S3, HTTPS redirect and resource-specific IAM. No raw submissions appear in records or application logs. Cloud auth and deployment require live testing.

### 9. Testing and actual results
65 non-browser automated tests were executed and passed; no failures. One browser test class was skipped because Chromium was unavailable (two methods not run). Live local HTTP verification confirmed health, HTML delivery, and three sample scans: URL 0/100 (low indicators), email 90/100 (high risk), message 75/100 (high risk). History returned three records and real analytics returned two high-risk scans and one low-indicator scan, average score 55.0. Tests use synthetic inputs, temporary databases, loopback HTTP integration and mocked AWS calls. Browser visual verification, SAM CLI lint/build and live AWS deployment remain unverified. No AWS resources were created. See TEST_REPORT.md for details.

### 10. Advantages
Offline usage, no external inference fees, explainability, metadata minimization, simple deployment and shared detection logic.

### 11. Limitations and future scope
An academic prototype cannot replace endpoint, mail or web protection. Heuristic weights are uncalibrated; language support is limited; no live website or email-header analysis. Future extensions include labeled model training with privacy controls, multilingual datasets, measured precision/recall, robust security testing and controlled real AWS deployment.

### 12. Conclusion
PhishGuard AI demonstrates a practical local-first cybersecurity workflow and an authenticated cloud-oriented architecture. It emphasizes understandable signals, avoiding suspicious content execution, privacy and real analytics rather than guarantees.

### References
AWS SAM developer guide, AWS API Gateway JWT authorizer guide, AWS CloudFront managed cache policies (links in AWS_Deployment_Guide.md); Python standard library documentation (https://docs.python.org/3/).
