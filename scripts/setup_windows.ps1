<#
.SYNOPSIS
    Fresh Windows installation, repair, and first-run verification script for AYAT OS.
#>
param(
    [switch]$Repair,
    [switch]$SkipFrontend
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

Write-Host "== AYAT Windows Setup & Verification ==" -ForegroundColor Cyan

# 1. Verify Python 3.11+
$pyCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $pyCmd) { throw "Python 3.11+ not found in PATH." }
$pyVer = & python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
Write-Host "Python detected: $pyVer"

# 2. Create or repair .venv
if (-not (Test-Path ".venv\Scripts\python.exe") -or $Repair) {
    if (-not (Test-Path ".venv\Scripts\python.exe")) {
        Write-Host "Creating .venv..."
        & python -m venv .venv
    }
    Write-Host "Installing Python dependencies from requirements.txt..."
    & .\.venv\Scripts\python.exe -m pip install --upgrade pip
    & .\.venv\Scripts\python.exe -m pip install -r requirements.txt
}

# 3. Frontend Web OS build
if (-not $SkipFrontend) {
    $npmCmd = Get-Command npm -ErrorAction SilentlyContinue
    if ($npmCmd -and (Test-Path "dashboard\web\package.json")) {
        if (-not (Test-Path "dashboard\web\node_modules") -or $Repair) {
            Write-Host "Installing frontend packages (npm ci)..."
            & npm --prefix dashboard\web ci
        }
        Write-Host "Building Web OS bundle..."
        & npm --prefix dashboard\web run build
    } else {
        Write-Host "npm not present — using prebuilt dashboard\static\os if present."
    }
}

# 4. Data dirs, SQLite migrations & first-run diagnostics (no secret overwrite)
& .\.venv\Scripts\python.exe -c "from core.paths import ensure_data_dirs; from core.migrations import run_migrations; from core.self_engineering import diagnose_and_heal; ensure_data_dirs(); print('Migrations:', run_migrations()); d = diagnose_and_heal(auto_fix=True); print('Diagnostics OK:', d['ok'])"

# 5. Offline startup + HAL probe
& .\.venv\Scripts\python.exe tools\test_desktop_startup.py

Write-Host "AYAT setup completed cleanly. Launch with: .\.venv\Scripts\python.exe main.py" -ForegroundColor Green
