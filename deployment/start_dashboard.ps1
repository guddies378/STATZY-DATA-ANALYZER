$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$VenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $VenvPython)) {
    throw "STATZY is not installed. Run deployment\install.ps1 first."
}

Set-Location $ProjectRoot

Write-Host "Starting STATZY Dashboard..." -ForegroundColor Cyan
& $VenvPython -m app.run_dashboard
