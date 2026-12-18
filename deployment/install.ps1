$ErrorActionPreference = "Stop"

# Locate the project root.
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

Write-Host "========================================" -ForegroundColor Cyan
Write-Host " STATZY DATA ANALYZER INSTALLER" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# Find Python 3.14.
$PythonExe = $null
$PythonLauncher = Get-Command py -ErrorAction SilentlyContinue

if ($PythonLauncher) {
    $Candidate = & $PythonLauncher.Source -3.14 -c "import sys; print(sys.executable)" 2>$null

    if ($LASTEXITCODE -eq 0 -and $Candidate) {
        $PythonExe = ($Candidate | Select-Object -Last 1).Trim()
    }
}

if (-not $PythonExe) {
    $PythonCommand = Get-Command python -ErrorAction SilentlyContinue

    if ($PythonCommand) {
        $Candidate = & $PythonCommand.Source -c "import sys; print(sys.executable)" 2>$null

        if ($LASTEXITCODE -eq 0 -and $Candidate) {
            $PythonExe = ($Candidate | Select-Object -Last 1).Trim()
        }
    }
}

if (-not $PythonExe) {
    throw "Python 3.14 was not found. Install Python 3.14 and try again."
}

# Verify the tested Python version.
$VersionOutput = & $PythonExe --version
Write-Host "Detected: $VersionOutput"

if ($VersionOutput -notmatch '^Python 3\.14\.') {
    throw "STATZY deployment currently requires tested Python 3.14."
}

# Create a dedicated deployment environment.
$VenvPath = Join-Path $ProjectRoot ".venv"
$VenvPython = Join-Path $VenvPath "Scripts\python.exe"

if (Test-Path $VenvPython) {
    Write-Host "Existing deployment environment found. Reusing it." -ForegroundColor Yellow
}
elseif (Test-Path $VenvPath) {
    throw "The .venv folder exists but is incomplete. Inspect it before proceeding."
}
else {
    Write-Host "Creating virtual environment..."
    & $PythonExe -m venv $VenvPath

    if ($LASTEXITCODE -ne 0) {
        throw "Virtual environment creation failed."
    }
}

# Create required directories without deleting existing content.
New-Item -ItemType Directory -Path (Join-Path $ProjectRoot "data") -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $ProjectRoot "logs") -Force | Out-Null

# Create .env only when it does not already exist.
$EnvFile = Join-Path $ProjectRoot ".env"
$EnvExample = Join-Path $ProjectRoot ".env.example"

if (-not (Test-Path $EnvFile)) {
    if (-not (Test-Path $EnvExample)) {
        throw ".env.example is missing."
    }

    Copy-Item $EnvExample $EnvFile
    Write-Host "Created .env from .env.example."
}
else {
    Write-Host "Existing .env found. Preserving it." -ForegroundColor Yellow
}

# Install production dependencies.
Write-Host "Installing production dependencies..."
& $VenvPython -m pip install -r (Join-Path $ProjectRoot "requirements.txt")

if ($LASTEXITCODE -ne 0) {
    throw "Dependency installation failed."
}

# Initialize database tables safely.
Write-Host "Initializing database..."
& $VenvPython -m app.init_db

if ($LASTEXITCODE -ne 0) {
    throw "Database initialization failed."
}

Write-Host ""
Write-Host "STATZY installation completed successfully!" -ForegroundColor Green
Write-Host "Deployment environment: .venv"
Write-Host "Database directory: data"
Write-Host "Log directory: logs"
