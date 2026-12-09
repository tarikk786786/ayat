# DEPLOYMENT — AYAT × Mark-LVIII

Canonical setup, development runtime, Docker integration gateways, and Windows desktop packaging guide.
See also [packaging/README.md](packaging/README.md) and [docs/MIGRATION_AND_ROLLBACK.md](docs/MIGRATION_AND_ROLLBACK.md).

## 1. Local Development Setup

```powershell
# Python environment (3.12 + PyQt6 + FastAPI + FastMCP + Playwright)
.\.venv\Scripts\python.exe main.py

# Rebuild React/R3F Web OS bundle into dashboard/static/os/
npm --prefix dashboard/web install
npm --prefix dashboard/web run build
```

## 2. Optional Self-Hosted Integration Bridges (`deploy/`)

- `deploy/activepieces/docker-compose.hobby.yml` — Self-hosted Activepieces integration gateway (`http://localhost:8080`, MCP path `/mcp/platform`).
- `deploy/composio/README.md`, `deploy/nango/README.md`, `deploy/open-connector/README.md` — Provider setup templates.

## 3. Windows Desktop Packaging (`packaging/`)

- Spec: `packaging/ayat.spec` (onedir PyInstaller packaging `main.py`, `gui/`, `core/`, `actions/`, `plugins/`, `skills/`, `dashboard/static/`).
- Build & Smoke: `packaging/build_windows.ps1`, `packaging/smoke_windows.ps1`, CI workflow `.github/workflows/windows-exe.yml`.
- Data vs Bundle separation: `core/paths.py` stores writable runtime data in `%LOCALAPPDATA%\AYAT` (or `AYAT_DATA_DIR`) when frozen.
