# Self-host Nango for AYAT

[Nango](https://github.com/NangoHQ/nango) — open-source OAuth, token refresh, syncs, actions, webhooks (~1,500 APIs).

## Quick start

Prefer Nango’s official Helm / Docker docs for production. Local experiment:

```bash
# See https://nango.dev/docs/guides/platform/self-hosting/self-managed
# Typical local server URL:
#   NANGO_SERVER_URL=http://localhost:3003
```

## Management MCP

Self-hosted Management MCP needs a **distinct hostname**:

```bash
NANGO_MANAGEMENT_MCP_SERVER_URL=https://mcp.example.com
```

Endpoint: `https://mcp.example.com/mcp` (must differ from `NANGO_SERVER_URL`).

Cloud MCP (hosted) uses `https://api.nango.dev/mcp` with:

- `Authorization: Bearer <NANGO_SECRET_KEY>`
- `provider-config-key`
- `connection-id`

## Wire into AYAT

Integrations panel → **Nango**:

- Enable
- `base_url` = your Nango server
- `secret_key` = environment secret (stored via AYAT `secretstore`)
- `mcp_url` = Management MCP base (optional; required for MCP REACHABLE)

App OAuth tokens stay encrypted inside Nango — AYAT does not duplicate them.
