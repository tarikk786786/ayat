# Skills, Plugins, Actions, and Real MCP Runtime

## 1. FastMCP 4 Central Gateway (`core/mcp/gateway.py`)
- Mounts modular domain sub-servers (`core`, `memory`, `browser`, `agents`, `actions`, `plugins`, `ext`) under one FastMCP 4 gateway.
- `AyatGatewayMiddleware` enforces authentication, agent-role RBAC (blocking web-facing roles from private memory), args-digest-bound two-step `approval_id` confirmation, timeouts, bounded retries, telemetry, and audit logs.

## 2. External MCP Client Manager (`core/mcp/client_manager.py`)
- Supports `stdio`, `streamable-http`, and `sse` MCP transports via the official `mcp` Python SDK.
- `CONNECTED` is claimed only after a live `initialize` + `tools/list` handshake; internal catalogs stay `INTERNAL`.

## 3. Skills, Plugins & Actions
- **Skills (`core/skill_registry.py`, `core/skill_smoke.py`, `core/capability_lifecycle.py`):** Structured `skills/*.json` + `SKILL.md` manifests with dependency checks and real smoke probes (`NO_RUNTIME` vs `SMOKE_PASSED`).
- **Plugins (`core/plugin_loader.py`, `core/plugin_catalog.py`, `plugins/`):** Drop-in plugins (`companion_checkin.py`, `jarvis_status.py`) discovered automatically and toggled persistently via `config_manager`.
- **Built-in Actions (`core/action_loader.py`, `actions/`):** 20 desktop/browser/file/system actions discovered dynamically and exposed through FastMCP 4.
