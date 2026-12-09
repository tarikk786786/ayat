# AYAT Windows packaging helper (run on Windows 10/11 with WebView2 runtime).
# Usage (PowerShell, from repo root):
#   .\packaging\build_windows.ps1
#
# This script refuses to pretend success on non-Windows hosts.

$ErrorActionPreference = "Stop"

if ($env:OS -ne "Windows_NT") {
  Write-Error "AYAT EXE packaging must run on Windows 10/11. Current OS is not Windows_NT."
  exit 2
}

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Host "== AYAT Windows build =="
Write-Host "1) Build Web OS assets"
Push-Location dashboard\web
npm install
npm run build
Pop-Location

Write-Host "2) Ensure PyInstaller"
python -m pip install --upgrade pyinstaller

Write-Host "3) Package onedir EXE (see packaging/ayat.spec)"
python -m PyInstaller packaging\ayat.spec --noconfirm

$exe = Join-Path $root "dist\AYAT\AYAT.exe"
if (-not (Test-Path $exe)) {
  Write-Error "Build finished but $exe was not found."
  exit 1
}

Write-Host "PASS  Built $exe"
Write-Host "Launch AYAT.exe directly. WebView2 Evergreen Runtime must be installed."
Write-Host "Optional companion mesh: copy a redistributable ayat.vrm to dashboard\static\os\avatars\"
