# AWS deployment guide (Windows)
**Status:** Infrastructure and scripts generated; actual AWS deployment, SAM CLI lint/build and PowerShell execution were not performed in the current environment. Validate before deploying. AWS services can incur costs.

## 1. Prerequisites
- AWS account with billing configured, permissions for CloudFormation, Lambda, API Gateway, DynamoDB, SNS, Logs, S3, CloudFront, Cognito and IAM role creation.
- Install the official AWS CLI v2, AWS SAM CLI and Python 3.12.
- Configure your authorized credentials using your organization's approved method. Prefer IAM Identity Center (`aws configure sso`) where available; never use root access keys or commit credentials.
- Verify: `aws --version`, `sam --version`, `python --version`, `aws sts get-caller-identity`.
- Create a billing budget and alerts in AWS Billing before deploying; serverless does not mean free.

## 2. Validate independently
From project root, run `sam validate --lint --region ap-south-1`. Review the template and AWS service quotas. The deploy script creates a temporary source staging directory to exclude local databases, virtual environments and credentials from the Lambda package.

## 3. Deploy only with authorization
Pick your region, stack name and globally available Cognito hosted domain prefix:
```powershell
.\scripts\deploy.ps1 -StackName phishguard-demo -Region ap-south-1 -CognitoDomainPrefix phishguard-demo-unique123
```
The script requires explicit DEPLOY confirmation, validates the template, builds the Lambda package, deploys the stack, reads outputs, writes public-only frontend config and uploads frontend assets to the private S3 bucket. It requests CloudFront invalidation.
Optional SNS:
```powershell
.\scripts\deploy.ps1 -StackName phishguard-demo -Region ap-south-1 -CognitoDomainPrefix phishguard-demo-unique123 -EnableNotifications -NotificationEmail "your-authorized-email@example.com"
```
Only the designated subscription recipient receives notifications; confirm the SNS subscription email. Subscribers are shared by the stack, not dynamically chosen by users. Alerts include only scan ID, category and score. Do not enter sensitive contents.

## 4. Create an authorized test user
Open the Cognito console, select the stack's user pool from the UserPoolId output, and use its admin create-user workflow with an email you control. Complete the password setup using Cognito's flow. Self-registration is disabled. Open FrontendUrl. Sign in; the site exchanges authorization code through PKCE, holds a short-lived access token within browser session storage, and sends it to API Gateway. Sign out when finished. The app does not implement automatic refresh token handling; sign in again when the session expires.

## 5. Verify deployment
- S3 public access is blocked and CloudFront serves the private bucket.
- Use a user session to test health, all three scan categories, history, analytics and report download.
- Test unauthenticated API requests (expected authentication error) and verify two separate users cannot see one another's history.
- Check CloudWatch logs for errors/retention. Never enable raw request logging.
- If notifications enabled, use a high-risk synthetic sample and opt in; verify the confirmed SNS subscription. Publishing success is not proof of email delivery.
- Verify throttling, CORS, TTL, user pool settings, IAM scopes and actual costs.

## 6. Cleanup
```powershell
.\scripts\cleanup.ps1 -StackName phishguard-demo -Region ap-south-1
```
The script checks stack description and outputs, requests exact stack name confirmation, empties only the stack's frontend bucket, and deletes the stack. This permanently deletes cloud scan data and resources. Wait for stack-delete-complete and inspect failures, if any. The SAM-managed artifact bucket may be shared; it is intentionally not removed. Check Billing and Cost Explorer afterwards.

## Official references
- SAM HTTP API: https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/sam-resource-httpapi.html
- SAM JWT authorization: https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/serverless-controlling-access-to-apis-oauth2-authorizer.html
- CloudFront cache policies: https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/using-managed-cache-policies.html
- API Gateway JWT: https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-jwt-authorizer.html
