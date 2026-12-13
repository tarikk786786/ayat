# Unified Integration Hub (Part H)

## Architecture

AYAT × Mark-LVIII combines the modular Integrations Gateway (`core/integrations/`) with Mark-LVIII's native Connector Ecosystem (`core/connector_ecosystem.py`), Secret Store (`core/secretstore.py`), and API Marketplace (`core/api_marketplace.py`).

### Components

- `core/integrations/gateway.py`: Curated Activepieces-backed gateway supporting Gmail, Google Calendar, Google Drive, WhatsApp, Telegram, GitHub, Slack, and custom webhooks. Stores settings via `memory/config_manager.py` and encrypts secrets via `core/secretstore.py` (never plaintext in source).
- `core/integrations/providers/`: Pluggable provider adapters behind `registry.py` (`activepieces_provider.py`, `composio.py`, `nango.py`, `open_connector.py`) with uniform `probe_one()` / `probe_all()` / `save_provider_config()` / `dashboard_bundle()`.
- `core/integrations/approvals.py`: Fail-closed approval queue preventing browser-supplied auto-approval (`approved=False` enforced on `/api/integrations/invoke`).
- `core/integrations/mcp_bridge.py`: Real health + OAuth discovery probe (`DISABLED`, `DISCONNECTED`, `READY`) synced to MCP server state without ever faking `CONNECTED`.
- `core/integrations/audit.py`: Redacts secrets (`api_key`, `token`, `secret`, `webhook_secret`, etc.) before publishing `integration.*` events to `core/event_bus.py`.
- `plugins/activepieces_gateway.py`: Natural-language brain/voice tool exposing Activepieces connections and curated actions.
- `dashboard/web/src/components/IntegrationsPanel.tsx`: Web/Desktop panel wired to `/api/integrations*`.

### Honest Licensing & Status Rules

- Official APIs and OAuth connectors remain labeled accurately; unofficial or self-hosted bridges (e.g. Docker Compose templates under `deploy/`) clearly indicate local setup requirements.
- Unconfigured or unreachable runtimes report `DISABLED` or `DISCONNECTED` rather than `CONNECTED`.

### Verification

- `tools/test_activepieces_gateway.py`
- `tools/test_integration_providers.py`
- `tools/test_connector_ecosystem.py`
- `tools/test_smart_home_and_marketplace.py`
