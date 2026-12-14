param([Parameter(Mandatory=$true)][string]$StackName,[Parameter(Mandatory=$true)][string]$Region)
$ErrorActionPreference = "Stop"
if (-not (Get-Command aws -ErrorAction SilentlyContinue)) { throw "AWS CLI required" }
$json = & aws cloudformation describe-stacks --stack-name $StackName --region $Region --output json
if ($LASTEXITCODE -ne 0) { throw "Cannot identify stack" }
$stack = ($json | ConvertFrom-Json).Stacks[0]
if ($stack.Description -ne "PhishGuard AI authenticated serverless security awareness prototype") { throw "Not a recognized PhishGuard AI stack" }
$out=@{}; $stack.Outputs | ForEach-Object {$out[$_.OutputKey]=$_.OutputValue}
if (-not $out.BucketName -or -not $out.DistributionId) { throw "Missing project resource outputs; inspect stack manually" }
Write-Host "Stack $StackName; bucket $($out.BucketName); distribution $($out.DistributionId); region $Region"
if ((Read-Host "Type the exact stack name to delete these project resources and scan metadata") -ne $StackName) { throw "Cancelled" }
& aws s3 rm "s3://$($out.BucketName)" --recursive --region $Region
if ($LASTEXITCODE -ne 0) { throw "Bucket cleanup failed" }
& aws cloudformation delete-stack --stack-name $StackName --region $Region
if ($LASTEXITCODE -ne 0) { throw "Stack deletion request failed" }
& aws cloudformation wait stack-delete-complete --stack-name $StackName --region $Region
if ($LASTEXITCODE -ne 0) { throw "Stack deletion not confirmed; inspect CloudFormation events" }
Write-Host "Stack deleted. Review shared SAM artifact bucket and billing separately; it was not deleted."
