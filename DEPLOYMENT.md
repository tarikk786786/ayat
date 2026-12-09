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

## 4. Deployment Options & Verified Trade-offs

| Option | Stack | Hardware / Cost | Privacy & Notes |
|---|---|---|---|
| **Local Windows Desktop (Recommended)** | Python 3.12 + PyQt6 + FastAPI + SQLite + Ollama/LM Studio | Local machine / Free (zero cloud cost except optional cloud LLM keys) | Full local data residency; required for GUI window/computer control |
| **Local / Self-Hosted Container (`Dockerfile` / `docker-compose.yml`)** | Docker / Docker Compose / Coolify + FastAPI + SQLite volumes (`./memory`, `./data`, `./skills`) | Host VPS/PC (512MB+ RAM, ~Free self-hosted) | Runs headless Brain, Web OS, Autonomous Workflows, Activepieces/MCP 24/7 |
| **Optional Cloud PaaS (Render / Railway / Cloudflare Tunnel)** | Docker runtime / TLS proxy (`Caddy`/`Cloudflare`) + optional external DB | ~Free–\$20+/mo | Must enforce strong auth tokens & HTTPS/WSS; do not expose desktop automation publicly |
| **Cloud SaaS Extensions (Supabase / Composio / Nango)** | Optional managed Postgres/OAuth bridges | Provider tiers | Secrets remain user-configured via `secretstore.py`; never commit `.env` |
