# AYAT Integration Providers

**Primary:** Activepieces · **Optional adapters:** OpenConnector, Nango, Composio  
**Code:** `core/integrations/` + `core/integrations/providers/`

## Comparison

| Provider | Open source | Self-host hobby | MCP | Role in AYAT |
|---|---|---|---|---|
| [Activepieces](https://github.com/activepieces/activepieces) | Yes | Yes (compose) | `/mcp`, `/mcp/platform` | **Primary** flows + connections + webhooks |
| [OpenConnector](https://github.com/oomol-lab/open-connector) | Yes (modified Apache-2.0) | Yes (Docker/Node) | `/mcp` + `/mcp/tools` | Actions/auth gateway, 1k+ providers |
| [Nango](https://github.com/NangoHQ/nango) | Yes | Yes (Helm/Docker) | Management MCP (dedicated host) / Cloud MCP | OAuth + tokens + syncs/actions |
| [Composio](https://github.com/ComposioHQ/composio) | **SDK only (MIT)** | Enterprise/BYOC (managed images) | Hosted session MCP | Optional managed toolkits — **not** a full OSS runtime |

## Architecture

```
AYAT brain / ORIN / dashboard
        │
        ▼
core/integrations/providers/registry.py
        ├─ activepieces  (primary — core/integrations/gateway.py)
        ├─ open_connector
        ├─ nango
        └─ composio      (honest managed label)
```

No duplicate OAuth inside AYAT. No fake `CONNECTED` MCP rows.

## Deploy notes

- `deploy/activepieces/`
- `deploy/open-connector/`
- `deploy/nango/`
- `deploy/composio/` (caveats only)

## API

- `GET /api/integrations` — Activepieces dashboard + all provider probes
- `GET /api/integrations/providers`
- `POST /api/integrations/config` — body includes `provider`
- `POST /api/integrations/probe` — `{ "provider": "…" }` or probe all

## Recommendation

1. Run **Activepieces** for flow automation + piece connections.  
2. Add **OpenConnector** when you want a pure open actions/MCP catalog beside flows.  
3. Add **Nango** when you need first-class OAuth/token/sync infrastructure.  
4. Use **Composio** only if you deliberately want its managed catalog/MCP and accept the proprietary runtime.
