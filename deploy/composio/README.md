# Composio (optional, managed runtime)

[Composio](https://github.com/ComposioHQ/composio) GitHub is the **MIT SDK/CLI**.  
The tool catalog, OAuth custody, execution engine, and hosted MCP sessions run on Composio’s
**managed** backend (Cloud / BYOC / enterprise Helm — not a hobby OSS runtime).

## Honesty for AYAT

- Prefer **Activepieces**, **OpenConnector**, or **Nango** for open self-host.
- Enable Composio in AYAT only when you accept a managed backend and have an API key.
- AYAT will never claim Composio is a fully open-source self-host stack.

## Wire into AYAT

Integrations panel → **Composio**:

- Enable
- `base_url` default `https://backend.composio.dev` (or enterprise/BYOC URL)
- `api_key` = Composio API key (`secretstore`)
- Optional `mcp_url` from a session (`composio.create(..., mcp=True)` → `session.mcp.url`)

Probe lists toolkits via API when the key works. Status stays `REACHABLE`/`REGISTERED` — never fake `CONNECTED`.
