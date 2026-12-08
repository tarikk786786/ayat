# Self-host OpenConnector for AYAT

[OpenConnector](https://github.com/oomol-lab/open-connector) — open-source auth/actions gateway
(~1k+ providers, MCP / SDK / HTTP / OpenAPI).

## Quick start (upstream compose)

```bash
git clone --depth 1 https://github.com/oomol-lab/open-connector.git
cd open-connector
docker compose up
# Console + API: http://localhost:3000
# MCP:          http://localhost:3000/mcp
curl -s http://localhost:3000/mcp/tools | head
```

Or pull the published image: `ghcr.io/oomol-lab/open-connector:latest`.

## Wire into AYAT

Integrations panel → **OpenConnector**:

- Enable
- `base_url` = `http://localhost:3000`
- `mcp_path` = `/mcp`
- Optional runtime token (Bearer) from the OpenConnector console

AYAT probes `/mcp/tools` and `/openapi.json`. Status becomes `REACHABLE` only when those succeed — never fake `CONNECTED`.

## License note

Modified Apache-2.0: self-host and embed freely; offering OpenConnector as a **hosted connector SaaS** to third parties requires a commercial license from OOMOL.
