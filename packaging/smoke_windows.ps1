# AYAT Windows smoke checklist (run on Windows 10/11 AFTER packaging\build_windows.ps1).
# Usage (PowerShell, from repo root or from dist\AYAT):
#   .\packaging\smoke_windows.ps1
#   .\packaging\smoke_windows.ps1 -ExePath "C:\path\to\dist\AYAT\AYAT.exe"
#   .\packaging\smoke_windows.ps1 -CiMode   # GitHub Actions: launch, observe, stop, write JSON
#
# This script never claims WebView2 success without probing the runtime and launching the EXE.

param(
  [string]$ExePath = "",
  [switch]$CiMode,
  [int]$ObserveSeconds = 15,
  [string]$ResultPath = ""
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
if (-not $ResultPath) {
  $ResultPath = Join-Path $root "packaging\smoke-result.json"
}

Write-Host "== AYAT Windows smoke =="
Write-Host "EXE: $ExePath"
Write-Host "CiMode: $CiMode"

$result = [ordered]@{
  ok            = $false
  exe           = $ExePath
  exe_exists    = $false
  webview2      = $false
  webview2_note = @()
  launched      = $false
  stayed_up     = $false
  pid           = $null
  exit_code     = $null
  observe_s     = $ObserveSeconds
  mode          = $(if ($CiMode) { "ci" } else { "interactive" })
  timestamp_utc = (Get-Date).ToUniversalTime().ToString("o")
}

if (-not (Test-Path $ExePath)) {
  $result.webview2_note += "AYAT.exe missing"
  ($result | ConvertTo-Json -Depth 4) | Set-Content -Path $ResultPath -Encoding UTF8
  Write-Error "AYAT.exe missing. Run packaging\build_windows.ps1 first (or download the windows-exe CI artifact)."
  exit 1
}
$result.exe_exists = $true

# WebView2 Evergreen Runtime presence (registry).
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
        $result.webview2 = $true
        $result.webview2_note += "WebView2 runtime registry pv=$pv at $rp"
      }
    } catch {}
  }
}
if (-not $result.webview2) {
  $result.webview2_note += "WebView2 Evergreen Runtime NOT detected. Install from https://developer.microsoft.com/microsoft-edge/webview2/"
}

Write-Host (($result.webview2_note) -join "`n")

Write-Host "Launching AYAT.exe (${ObserveSeconds}s observe)…"
$proc = Start-Process -FilePath $ExePath -PassThru -WorkingDirectory (Split-Path -Parent $ExePath)
$result.launched = $true
$result.pid = $proc.Id
Start-Sleep -Seconds $ObserveSeconds

if ($proc.HasExited) {
  $result.exit_code = $proc.ExitCode
  ($result | ConvertTo-Json -Depth 4) | Set-Content -Path $ResultPath -Encoding UTF8
  Write-Error "AYAT.exe exited early with code $($proc.ExitCode). Check logs under %LOCALAPPDATA%\AYAT or beside the EXE."
  exit 1
}

$result.stayed_up = $true
$result.ok = $true
Write-Host "PASS  AYAT.exe still running after ${ObserveSeconds}s (pid=$($proc.Id))."

if ($CiMode) {
  Write-Host "CI mode: stopping AYAT.exe after soft smoke…"
  try { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue } catch {}
  Start-Sleep -Seconds 2
  ($result | ConvertTo-Json -Depth 4) | Set-Content -Path $ResultPath -Encoding UTF8
  if (-not $result.webview2) {
    Write-Host "WARN  WebView2 runtime missing on this runner — process smoke still PASS; embed may be UNAVAILABLE."
    # Soft-green for process launch; exit 0 so packaging gate can advance with honest WV2 note.
    exit 0
  }
  Write-Host "PASS  CI soft-smoke: process stayed up; WebView2 runtime detected."
  exit 0
}

Write-Host "Manual checks required for full EXE-5 interactive QA:"
Write-Host "  [ ] Command Center humanoid companion visible (not particle-only)"
Write-Host "  [ ] Header shows AUTHED / AUTH REQUIRED — never fake BACKEND CONNECTED"
Write-Host "  [ ] Browser / Web OS Host embed attempts WebView2 without crashing"
Write-Host "  [ ] Always Listening / PTT / Send produce listen→act→speak"
Write-Host "  [ ] AI Office departments + relationships load"
Write-Host "Leave the process running for interactive QA, or Stop-Process -Id $($proc.Id)"

($result | ConvertTo-Json -Depth 4) | Set-Content -Path $ResultPath -Encoding UTF8

if (-not $result.webview2) {
  Write-Host "WARN  WebView2 runtime missing — embed surfaces will report UNAVAILABLE honestly."
  exit 3
}

Write-Host "PASS  WebView2 runtime detected + EXE stayed up (smoke gate soft-green)."
exit 0
