$ErrorActionPreference = "Stop"
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
  python -m compileall -q backend local_server.py
  if ($LASTEXITCODE -ne 0) { throw "Python compile failed" }
  python -m unittest discover -v
  if ($LASTEXITCODE -ne 0) { throw "Tests failed" }
  if (Get-Command node -ErrorAction SilentlyContinue) {
    node --check frontend/app.js
    if ($LASTEXITCODE -ne 0) { throw "JavaScript check failed" }
  }
  if (Get-Command sam -ErrorAction SilentlyContinue) {
    sam validate --lint
    if ($LASTEXITCODE -ne 0) { throw "SAM validation failed" }
  } else { Write-Host "SAM CLI unavailable; AWS lint not run." }
} finally { Pop-Location }
