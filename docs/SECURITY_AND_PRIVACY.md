# Security, Privacy & Permission Architecture

## 1. Defense-in-Depth Layers

1. **API & Session Authentication (`dashboard/server.py`):**
   - Pairing-key / PIN login with PBKDF2-HMAC-SHA256 derived AES-GCM transport framing (`NO ENC` honestly displayed on plain HTTP loopback).
   - Face Lock (`423`) and Bearer token enforcement across `/api/*` endpoints.
   - Per-route rate limiting (`_check_rate`) on chat, TTS, and mutation routes.
2. **Central Permission Broker (`core/permission_broker.py`):**
   - Tracks explicit states (`unsupported`, `not_detected`, `not_configured`, `prompt`, `granted`, `denied`, `revoked`, `expired`, `degraded`, `connected`) persisted in SQLite (`permission_grants` + `permission_audit_logs`).
   - Distinguishes OS/hardware capability discovery from active user permission grants.
3. **Fail-Closed Task & Tool Policies (`core/orin_control_plane.py` & `core/mcp/gateway.py`):**
   - Unknown ORIN actions and disguised destructive task texts classify at level 3 (`WAITING_APPROVAL`).
   - FastMCP 4 `AyatGatewayMiddleware` enforces role-based access (`_WEB_ROLES` cannot read/write private personal memory) and args-digest-bound two-step `approval_id` confirmation (`PENDING -> APPROVED -> CONSUMED`).
4. **Secrets & Untrusted Input Hygiene (`core/secretstore.py`, `core/desktop_services.py`):**
   - Secrets live in `.env`, `config/api_keys.json` (via `memory/config_manager.py`), or `secretstore.py` (never committed).
   - `redact_secrets()` strips API keys, GitHub tokens, Bearer tokens, and `sk-*` patterns before persistence or diagnostic export.
   - Web/file tool outputs are delimited with `<<<UNTRUSTED ...>>>` markers in `core/tasks/` and `core/prompt.txt`.
