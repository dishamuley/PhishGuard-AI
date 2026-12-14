# Architecture
## Local architecture
```
Browser (HTML / CSS / JS) -- loopback HTTP --> Python HTTP server
                                               |
                                      shared API router
                                               |
                               validation -> rule engine
                                               |
                                scanner service -> SQLite
                                               |
                                    simulated notification
```
A single process serves static assets and JSON APIs. The API sees input temporarily, computes distinct flags, persists metadata, and returns an explanation. Raw content stays out of logs and storage.

## AWS architecture
```
                 +------------------------+
                 | Browser / Cognito PKCE |
                 +----------+-------------+
                            |
                   HTTPS frontend assets
                            v
                CloudFront + OAC --> Private S3
                            |
          Browser sends authenticated HTTPS API calls
                            v
                API Gateway HTTP API (JWT)
                            |
                     Lambda / Python
                     /      |       \
             DynamoDB       |       SNS (optional)
          owner partition   |       high risk + opt-in
          TTL expiry        v
                       CloudWatch logs
```
Cognito authenticates users with OAuth authorization code and PKCE. API Gateway validates access tokens and Lambda uses the trusted subject claim for storage. CORS restricts browser requests to the CloudFront origin, with throttling configured. The local and cloud transports use the same router and detection engine.

## Data flow
1. User submits text and selects category and optional notification.
2. Transport checks body size and JSON format; cloud authorizer authenticates.
3. ScanRequest validates input types and lengths.
4. Engine parses strings and matches distinct indicators without network calls.
5. Score is capped at 100, classification selected, guidance attached.
6. Metadata inserted with UUID, category, score, classification and timestamps.
7. Notification is optionally simulated or published, independent of persistence success.
8. Browser renders result with textContent and can download JSON.
9. History and analytics derive from the most recent active metadata.

## Data schema
SQLite primary key (owner, scan_id), index (owner, timestamp). DynamoDB partition key owner, sort key timestamp#UUID. Other fields category, risk_score, classification, timestamp and expires_at (epoch seconds). There is no raw content column. Local owner is a fixed identifier; cloud owner is the authenticated Cognito subject. Query caps: history 200, analytics 500; DynamoDB query also limits pagination to 20 pages. DynamoDB TTL is asynchronous; the repository filters expired items at read time.
