# RELEASE PROCESS — AYAT × Mark-LVIII

## 1. Pre-Release Gate
1. Confirm clean Git working tree on integration/release branch (never commit `.env`, `config/api_keys.json`, or `*.db`).
2. Run full offline & E2E verification:
   ```powershell
   .\.venv\Scripts\python.exe tools\verify_push_ready.py
   .\.venv\Scripts\python.exe tools\test_prompt4_workflows.py
   .\.venv\Scripts\python.exe tools\test_prompt5_production.py
   .\.venv\Scripts\python.exe tools\test_runtime_unification.py
   .\.venv\Scripts\python.exe tools\test_desktop_startup.py
   ```
3. Run pre-release DB backup validation (`prepare_update_backup()`).

## 2. CI/CD Workflows
- **Development CI** (`.github/workflows/ayat-quality.yml`, `ayat-ci.yml`): Runs TypeScript/Vite build + `compileall` + unit/contract/unification/autonomy/production suites on PRs & pushes (`main`, `fix/**`, `integration/**`).
- **Versioned Release Pipeline** (`.github/workflows/ayat-release.yml`): Runs on `workflow_dispatch` or `v*.*.*` tags — verifies Ubuntu test suite first, then builds `AYAT.exe` (`packaging/build_windows.ps1`) and runs `-CiMode` smoke test (`packaging/smoke_windows.ps1`) on `windows-latest`.

## 3. Authorized Push Policy
- Push only to authorized fork/origin (`git push -u ayat integration/ayat-mark-lviii-jarvis`). Never push or `--force` push to upstream `FatihMakes/Mark-LVIII`.
