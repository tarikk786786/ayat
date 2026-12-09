# SECURITY — AYAT × Mark-LVIII

Canonical security architecture index. Detailed implementation notes: [docs/SECURITY_AND_PRIVACY.md](docs/SECURITY_AND_PRIVACY.md) and [docs/EVENTS_AND_OBSERVABILITY.md](docs/EVENTS_AND_OBSERVABILITY.md).

## Controls & Guarantees

1. **Secrets Hygiene**: `.env`, `config/api_keys.json`, keys, and tokens are `.gitignore`d and never hardcoded; encrypted credentials use `core/secretstore.py` (Fernet) and integrations secrets never return in API payloads (`public_settings()`).
2. **Authentication**: Dashboard routes require bearer/PIN session auth (`_auth(req)`); `/api/dev/session` is localhost-only and fail-closed unless `AYAT_DEV_AUTH=1`.
3. **Permission Broker (`core/permission_broker.py`)**: Persists capability grants & audit logs in SQLite (`memory/ayat_os.db`); enforced by `actions/computer_control.py`, `actions/window_control.py`, `core/desktop_services.py`, and `core/brain_orchestrator.py`.
4. **Fail-Closed Approvals**: Destructive PowerShell commands (`_DESTRUCTIVE_RE` in `core/desktop_services.py`) return HTTP 403 `APPROVAL_REQUIRED` unless `approved=True`; external webhook/integration dispatch via `/api/integrations/invoke` forces `approved=False` and queues explicit user approval (`WAITING_APPROVAL`).
5. **Self-Modification Safety (`core/self_engineering.py`)**: Blocks protected secret/env/git targets (`BLOCKED_PROTECTED_PATH`) and separates `suggest_only`, `sandbox_branch`, and `approved_execute`; `security_audit()` checks Python modules for hardcoded secrets and `shell=True`.
6. **Secret Redaction**: `core/event_bus.py`, `core/desktop_services.py`, and `core/integrations/audit.py` strip API keys/Bearer tokens before logging.
