param(
  [Parameter(Mandatory=$true)][ValidatePattern('^[a-z][a-z0-9-]{2,39}$')][string]$StackName,
  [Parameter(Mandatory=$true)][string]$Region,
  [Parameter(Mandatory=$true)][ValidatePattern('^[a-z0-9][a-z0-9-]{1,48}[a-z0-9]$')][string]$CognitoDomainPrefix,
  [switch]$EnableNotifications,
  [string]$NotificationEmail = ""
)
$ErrorActionPreference = "Stop"
function Run-Checked { param([string]$Command, [string[]]$Arguments)
  & $Command @Arguments
  if ($LASTEXITCODE -ne 0) { throw "$Command failed ($LASTEXITCODE)" }
}
$Root = Split-Path -Parent $PSScriptRoot
foreach ($cmd in @("aws","sam","python")) { if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) { throw "$cmd is not installed" } }
Run-Checked aws @("sts","get-caller-identity","--region",$Region)
if ((Read-Host "Type DEPLOY to create/update chargeable AWS resources in $Region") -ne "DEPLOY") { throw "Deployment cancelled" }
$stage = Join-Path ([IO.Path]::GetTempPath()) ("phishguard-" + [guid]::NewGuid())
New-Item -ItemType Directory $stage | Out-Null
try {
  Copy-Item (Join-Path $Root "backend") $stage -Recurse
  Get-ChildItem $stage -Filter __pycache__ -Recurse -Directory | Remove-Item -Recurse -Force
  Copy-Item (Join-Path $Root "template.yaml") $stage
  Copy-Item (Join-Path $Root "requirements.txt") $stage
  Push-Location $stage
  try {
    Run-Checked sam @("validate","--lint","--region",$Region)
    Run-Checked sam @("build")
    $settings = @("CognitoDomainPrefix=$CognitoDomainPrefix","EnableNotifications=$($EnableNotifications.IsPresent.ToString().ToLower())")
    if ($NotificationEmail) { $settings += "NotificationEmail=$NotificationEmail" }
    Run-Checked sam (@("deploy","--stack-name",$StackName,"--region",$Region,"--resolve-s3","--capabilities","CAPABILITY_IAM","--no-fail-on-empty-changeset","--parameter-overrides") + $settings)
  } finally { Pop-Location }
  $json = & aws cloudformation describe-stacks --stack-name $StackName --region $Region --query "Stacks[0].Outputs" --output json
  if ($LASTEXITCODE -ne 0) { throw "Could not read stack outputs" }
  $out = @{}; ($json | ConvertFrom-Json) | ForEach-Object { $out[$_.OutputKey] = $_.OutputValue }
  $assets = Join-Path $stage "site"; Copy-Item (Join-Path $Root "frontend") $assets -Recurse
  $config = @{ mode="aws"; apiBase=$out.ApiUrl; clientId=$out.ClientId; authDomain=$out.AuthDomain } | ConvertTo-Json -Compress
  # Write without BOM; this config contains only public identifiers.
  [IO.File]::WriteAllText((Join-Path $assets "config.js"),"window.PHISHGUARD_CONFIG = Object.freeze($config);",[Text.UTF8Encoding]::new($false))
  Run-Checked aws @("s3","sync",$assets,"s3://$($out.BucketName)","--cache-control","no-cache","--region",$Region)
  Run-Checked aws @("cloudfront","create-invalidation","--distribution-id",$out.DistributionId,"--paths","/*")
  Write-Host "Frontend: $($out.FrontendUrl)  API: $($out.ApiUrl)"
  Write-Host "User pool: $($out.UserPoolId). Create a test user in Cognito before signing in."
} finally {
  if (Test-Path $stage) { Remove-Item $stage -Recurse -Force }
}
