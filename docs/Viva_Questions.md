# Viva questions and answers
1. **What is PhishGuard AI?** An explainable phishing and scam indicator analysis prototype with local and AWS deployment modes.
2. **What is phishing?** Social engineering that attempts to trick people into revealing information or taking unsafe actions.
3. **What input types are supported?** URLs, email subject/body and scam or SMS text.
4. **Does it visit links?** No. It performs local string parsing only.
5. **Is it machine learning?** No. The current implementation is a deterministic rules engine.
6. **How is risk calculated?** Sum distinct matched weights and cap at 100.
7. **What are the score bands?** 0–29 low indicators; 30–59 suspicious; 60–100 high risk.
8. **Why deduplicate indicators?** Repeated phrases should not artificially increase a score.
9. **Does a low score prove safety?** No; rules can miss real threats.
10. **Why use URL parsing?** To inspect hostname, scheme and user information without fetching the link.
11. **What is a URL shortener indicator?** A known shortening service that can hide the destination.
12. **What is social engineering?** Manipulating people into actions through trust, urgency or deception.
13. **What is an OTP indicator?** A pattern suggesting a request for a one-time password.
14. **Why use SQLite locally?** It is file-based, lightweight, and requires no external database.
15. **What gets stored?** Scan ID, category, score, classification, timestamp, expiry and owner key.
16. **Why avoid original content persistence?** To reduce unnecessary privacy exposure.
17. **What is AWS Lambda?** A managed service that runs functions on demand.
18. **What is API Gateway?** A managed interface between clients and backend APIs.
19. **Why use an HTTP API?** It provides lightweight routing, authentication and throttling.
20. **What is DynamoDB?** A managed NoSQL key-value/document database.
21. **What is TTL?** Time to live; it marks records for expiration and asynchronous deletion.
22. **What are the partition and sort keys?** Owner and timestamp-prefixed scan ID.
23. **What is SNS?** A managed publish/subscribe notification service.
24. **When are notifications sent?** Cloud opt-in, enabled configuration, high-risk score, and configured topic must all apply.
25. **Does local notification send email?** No, it simulates the notification.
26. **What is CloudWatch?** AWS monitoring and logging service.
27. **What is S3?** Object storage; it hosts private frontend assets.
28. **What is CloudFront?** A content delivery network used to deliver the frontend over HTTPS.
29. **What is OAC?** Origin Access Control, which allows CloudFront to securely access private S3 assets.
30. **What is Cognito?** AWS managed user authentication and token issuance.
31. **What is a JWT?** A signed token carrying claims that an API authorizer validates.
32. **What is PKCE?** Proof Key for Code Exchange; it binds OAuth code exchange to the initiating client.
33. **What is IAM least privilege?** Granting only permissions required for a task.
34. **What is CORS?** Browser-controlled cross-origin request policy; it is not a substitute for authentication.
35. **How do analytics work?** They count real unexpired recent scan metadata and compute average score.
36. **What is SAM?** AWS Serverless Application Model, an infrastructure-as-code framework.
37. **Why use parameterized SQL?** To treat values as data rather than executable SQL.
38. **What are key limitations?** English-focused rules, false positives/negatives, no live reputation or attachment analysis.
39. **What is future scope?** Calibrated ML using labeled datasets and privacy-preserving evaluation, multilingual models, and security reviews.
40. **Is serverless guaranteed free?** No; usage, storage, traffic and notifications can incur charges.
