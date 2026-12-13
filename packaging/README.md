# AYAT Windows packaging

| Artifact | Path | Status |
|---|---|---|
| PyInstaller spec | `packaging/ayat.spec` | Scaffolded |
| Build script | `packaging/build_windows.ps1` | Windows-only |
| Desktop plan | `docs/AYAT_DESKTOP_EXE_PLAN.md` | EXE-0…EXE-2 done; EXE-3/4/5 need Windows |

## Honest blockers on this Linux agent host

- Cannot produce a verified `AYAT.exe` here (`UNSUPPORTED_OS` for WebView2 embed).
- Run `build_windows.ps1` on the user Windows machine after `pip install qtwebview2` and Edge WebView2 Runtime.

## Expected launch path

1. Build on Windows → `dist/AYAT/AYAT.exe`
2. Double-click EXE (starts Qt shell + local dashboard; does **not** open Chrome as the shell)
3. Optional: place redistributable `ayat.vrm` under `dashboard/static/os/avatars/`

## CI

GitHub Actions workflow `.github/workflows/windows-exe.yml` builds the onedir artifact on `windows-latest`. Download the artifact and run `AYAT.exe` on a machine with WebView2 Runtime to complete EXE-5 smoke.

## Windows smoke (EXE-5)

After a successful onedir build (local `build_windows.ps1` or GitHub Actions artifact `AYAT-windows-onedir`):

```powershell
.\packaging\smoke_windows.ps1
# or
.\packaging\smoke_windows.ps1 -ExePath .\dist\AYAT\AYAT.exe
```

Requires Windows 10/11 + WebView2 Evergreen Runtime. Exit codes: `0` soft-green (runtime + process stayed up), `1` hard fail, `2` wrong OS, `3` runtime missing.
