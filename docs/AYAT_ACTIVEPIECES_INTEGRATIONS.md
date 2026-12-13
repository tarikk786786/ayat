# AYAT × Activepieces — Integrations Gateway

**Status:** Phase 1 adapter (honest) · Branch work under `core/integrations/`  
**Created by:** Tarik Islam

## Goal

Make [Activepieces](https://github.com/activepieces/activepieces) AYAT’s **central integrations gateway** without rebuilding OAuth per app inside AYAT, and without claiming fake CONNECTED MCP sessions.

Optional sibling adapters (OpenConnector, Nango, Composio) live under `core/integrations/providers/` — see `docs/AYAT_INTEGRATIONS_PROVIDERS.md`.

## Architecture (preserved)

```
Voice / Chat / Dashboard
        │
        ▼
AYAT brain + action_loader + ORIN approvals
        │
        ▼
core/integrations/gateway.py  ← adapter only
        │
        ▼
Self-hosted Activepieces
  ├─ Connections (OAuth / API keys encrypted by AP)
  ├─ Flows + webhooks
  └─ Built-in MCP server  /mcp  ·  /mcp/platform
```

AYAT brain, memory, voice, PyQt Live UI, and FastAPI/React OS are unchanged. The gateway is a modular adapter.

## Self-host

See `deploy/activepieces/`:

```bash
cd deploy/activepieces
cp env.example .env
docker compose -f docker-compose.hobby.yml -p ayat-activepieces --env-file .env up -d
curl http://localhost:8080/api/v1/health
```

Hobby = single container (PGLite). For production use Activepieces’ official PostgreSQL + Redis installer.

## MCP wiring

| Item | Value |
|---|---|
| Platform MCP URL | `{base_url}/mcp/platform` |
| Project MCP URL | `{base_url}/mcp` |
| Auth | OAuth (browser) — handled by the MCP client |
| AYAT catalogue id | `mcp_activepieces` |

Honesty labels:

| Status | Meaning |
|---|---|
| DISABLED | Gateway off in settings |
| UNREACHABLE | `/api/v1/health` failed |
| REACHABLE | Health OK + `/.well-known/oauth-authorization-server` OK |
| REGISTERED | Catalogue only / partial probe |
| CONNECTED | **Not set** until a real MCP `initialize` + `tools/list` succeeds |

## Dashboard

OS section **Integrations**:

- Enable gateway, base URL, MCP path, project id, API key, inbound webhook secret
- Curated pieces + live connection status (when API key + project id work)
- Pending approvals for sensitive actions
- Flow-run activity + AYAT audit trail

APIs:

- `GET /api/integrations`
- `POST /api/integrations/config`
- `POST /api/integrations/probe`
- `POST /api/integrations/invoke` (fail-closed; never trusts client `approved`)
- `GET/POST /api/integrations/approvals…`
- `POST /api/integrations/webhook` (shared secret)

## Credentials (where they live)

| Secret | Stored in |
|---|---|
| Gmail / Google / Slack / GitHub / Notion / WhatsApp / Telegram tokens | **Activepieces Connections only** |
| Activepieces Platform API key (optional, list connections) | AYAT `config/api_keys.json` via `secretstore` |
| AYAT inbound webhook secret | AYAT `secretstore` |
| App OAuth client secrets | Activepieces (or your IdP) — not duplicated in AYAT |

### Per-integration hints

| App | Auth in Activepieces | Notes |
|---|---|---|
| WhatsApp Business | Meta Cloud API token + phone number id | Sending is sensitive → AYAT approval |
| Gmail | Google OAuth | Least-privilege mail scopes |
| Google Workspace (Sheets/Drive) | Google OAuth | Drive write treated sensitive |
| Telegram | BotFather token | Sending sensitive |
| GitHub | OAuth or fine-grained PAT | Repo write sensitive |
| Slack | Slack OAuth app | `chat:write` minimum |
| Notion | Integration token / OAuth | Workspace write |

## Invoking tools from AYAT

Phase 1 does **not** fake MCP `tools/call` without OAuth. Approved path:

1. User builds an Activepieces flow with a **Webhook** trigger + piece actions.
2. AYAT `invoke` / plugin requests the action.
3. Sensitive actions enter `WAITING_APPROVAL`.
4. After approve, AYAT POSTs to the webhook URL and audits the result.

Inbound: Activepieces can POST to `/api/integrations/webhook?secret=…` (or `X-Ayat-Webhook-Secret`).

## Security controls

- Secrets never logged (`audit.redact`)
- Least privilege via Activepieces piece sets + AYAT `allowed_pieces`
- Fail-closed approvals for sensitive verbs / curated sensitive pieces
- Client `approved: true` on `/api/integrations/invoke` is ignored
- Webhook receiver requires shared secret when configured

## Plugin

`plugins/activepieces_gateway.py` — voice-discoverable `status | pieces | approvals | invoke`.

## Tests

`tools/test_activepieces_gateway.py` (wired into `tools/test_ayat_suite.py`).
