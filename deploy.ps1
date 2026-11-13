# ==============================================================================
# Resume Builder Microservice - AWS Lambda Deployment Wrapper
# ==============================================================================
# Usage:
#   .\deploy.ps1
#
# Prerequisite:
#   Ensure .env contains your AWS and LLM credentials:
#     AWS_ACCESS_KEY_ID=...
#     AWS_SECRET_ACCESS_KEY=...
#     AWS_REGION=ap-southeast-2
# ==============================================================================

$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
Set-Location $scriptDir

# Find Python executable
$pythonExe = "python"
if (Test-Path "$scriptDir\venv\Scripts\python.exe") {
    $pythonExe = "$scriptDir\venv\Scripts\python.exe"
} elseif (Test-Path "$scriptDir\.venv\Scripts\python.exe") {
    $pythonExe = "$scriptDir\.venv\Scripts\python.exe"
}

Write-Host "Using Python: $pythonExe" -ForegroundColor Cyan
& $pythonExe "$scriptDir\deploy.py" @args
if ($LASTEXITCODE -ne 0) {
    Write-Host "`n[Deployment Failed] Check error output above." -ForegroundColor Red
    exit $LASTEXITCODE
}
