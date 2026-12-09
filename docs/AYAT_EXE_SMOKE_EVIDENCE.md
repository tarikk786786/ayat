# AYAT Windows EXE soft-smoke evidence

**Source:** GitHub Actions `windows-exe.yml` run `48258048011`  
**Branch:** `cursor/reference-integration-map-007b` @ `5012808`  
**Artifact:** `AYAT-windows-smoke` → `smoke-result.json`  
**When (UTC):** 2026-12-09T08:11:51Z · **Asia/Calcutta:** 2026-12-09 1:41 PM IST  

## Result (verbatim fields)

| Field | Value |
|---|---|
| ok | true |
| exe | dist\AYAT\AYAT.exe |
| exe_exists | true |
| launched | true |
| stayed_up | true |
| observe_s | 20 |
| webview2 | true |
| webview2_note | WebView2 runtime registry pv=158.0.4370.45 (HKLM EdgeUpdate client) |
| mode | ci |
| pid | 10168 |

## What this proves

- PyInstaller onedir build produces a launchable `AYAT.exe` on `windows-latest`.
- Process remained alive for the full observe window (did not crash on start).
- WebView2 Evergreen Runtime was present on the runner (registry probe).

## What this does **not** replace

Interactive desktop QA still recommended on a user Windows 10/11 machine:

- Command Center humanoid companion visible (not particle-only)
- AUTHED / AUTH REQUIRED honesty (never fake BACKEND CONNECTED)
- Built-in Browser / Web OS Host embed path
- Always Listening / PTT / Send listen→act→speak
- AI Office departments + relationships

Use: download `AYAT-windows-onedir` artifact, then `.\packaging\smoke_windows.ps1` without `-CiMode` for interactive checks.
