# 3–5 minute demo
**0:00–0:35 — Problem:** Phishing emails, malicious-looking links and fraudulent messages use social engineering to pressure people. PhishGuard AI helps users recognize warning signs without opening suspicious links.

**0:35–1:15 — Solution:** Start with `python local_server.py --open`. Show dashboard; explain real stored metadata and connection status. Explain local SQLite mode vs AWS serverless design.

**1:15–2:30 — Live scans:** Use the URL example and analyze; show HTTP and account wording. Use the email example; point to password/OTP, urgency and suspension indicators. Try the scam message example and explain prize and payment flags. Request a notification; point out that local simulation sends no email. Download JSON analysis.

**2:30–3:15 — History and analytics:** Open history and filter by risk or type. Open analytics, explain actual counts, last seven UTC days, and average heuristic score. Show that original message contents are excluded.

**3:15–4:00 — Architecture:** Browser calls API Gateway with Cognito access token in cloud mode. Lambda applies the same rules, DynamoDB keeps metadata and TTL, optional SNS alerts, CloudWatch logs, and CloudFront serves private S3 assets.

**4:00–4:30 — Testing and limitations:** Show TEST_REPORT.md. Explain that this is a transparent rules engine, not a trained ML model. It works offline but does not validate live reputation or guarantee safety. AWS deployment and live browser testing require the appropriate environment.
