# AYAT Windows smoke checklist (run on Windows 10/11 AFTER packaging\build_windows.ps1).
# Usage (PowerShell, from repo root or from dist\AYAT):
#   .\packaging\smoke_windows.ps1
#   .\packaging\smoke_windows.ps1 -ExePath "C:\path\to\dist\AYAT\AYAT.exe"
#
# This script never claims WebView2 success without probing the runtime and launching the EXE.

param(
  [string]$ExePath = ""
)

$ErrorActionPreference = "Stop"

if ($env:OS -ne "Windows_NT") {
  Write-Error "Smoke must run on Windows_NT. Current host is not Windows."
  exit 2
}

$root = Split-Path -Parent $PSScriptRoot
if (-not $ExePath) {
  $ExePath = Join-Path $root "dist\AYAT\AYAT.exe"
}

Write-Host "== AYAT Windows smoke =="
Write-Host "EXE: $ExePath"

if (-not (Test-Path $ExePath)) {
  Write-Error "AYAT.exe missing. Run packaging\build_windows.ps1 first (or download the windows-exe CI artifact)."
  exit 1
}

# WebView2 Evergreen Runtime presence (registry + known folder).
$wv2Ok = $false
$wv2Notes = @()
$regPaths = @(
  "HKLM:\SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}",
  "HKLM:\SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}",
  "HKCU:\SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
)
foreach ($rp in $regPaths) {
  if (Test-Path $rp) {
    try {
      $pv = (Get-ItemProperty $rp -ErrorAction SilentlyContinue).pv
      if ($pv) {
        $wv2Ok = $true
        $wv2Notes += "WebView2 runtime registry pv=$pv at $rp"
      }
    } catch {}
  }
}
if (-not $wv2Ok) {
  $wv2Notes += "WebView2 Evergreen Runtime NOT detected. Install from https://developer.microsoft.com/microsoft-edge/webview2/"
}

Write-Host ($wv2Notes -join "`n")

Write-Host "Launching AYAT.exe (15s observe)…"
$proc = Start-Process -FilePath $ExePath -PassThru
Start-Sleep -Seconds 15
if ($proc.HasExited) {
  Write-Error "AYAT.exe exited early with code $($proc.ExitCode). Check logs under %APPDATA%\AYAT or beside the EXE."
  exit 1
}

Write-Host "PASS  AYAT.exe still running after 15s (pid=$($proc.Id))."
Write-Host "Manual checks required for EXE-5:"
Write-Host "  [ ] Command Center humanoid companion visible (not particle-only)"
Write-Host "  [ ] Header shows AUTHED / AUTH REQUIRED — never fake BACKEND CONNECTED"
Write-Host "  [ ] Browser / Web OS Host embed attempts WebView2 without crashing"
Write-Host "  [ ] Always Listening / PTT / Send produce listen→act→speak"
Write-Host "  [ ] AI Office departments + relationships load"
Write-Host "Leave the process running for interactive QA, or Stop-Process -Id $($proc.Id)"

if (-not $wv2Ok) {
  Write-Host "WARN  WebView2 runtime missing — embed surfaces will report UNAVAILABLE honestly."
  exit 3
}

Write-Host "PASS  WebView2 runtime detected + EXE stayed up (smoke gate soft-green)."
exit 0
