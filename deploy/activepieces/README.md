# Self-host Activepieces for AYAT

AYAT uses **Activepieces** as its integrations gateway. OAuth tokens and API
keys for WhatsApp, Gmail, Slack, GitHub, Notion, etc. are stored **inside
Activepieces** (encrypted connections). AYAT never duplicates those secrets.

## Hobby (this folder)

Lightweight single-container install (embedded PGLite + in-memory Redis):

```bash
cd deploy/activepieces
cp env.example .env
docker compose -f docker-compose.hobby.yml -p ayat-activepieces --env-file .env up -d
curl http://localhost:8080/api/v1/health
```

Open http://localhost:8080 and create the first admin account.

## Wire into AYAT

1. In Activepieces: connect apps under **Connections** (OAuth/API as required).
2. Open **MCP** in the sidebar → copy `/mcp/platform` URL.
3. In AYAT Integrations dashboard (or settings):
   - `base_url` = `http://localhost:8080`
   - `mcp_path` = `/mcp/platform`
   - Platform **API key** + **project id** (to list live connections/runs)
4. AYAT status meanings:
   - `DISABLED` — gateway off
   - `UNREACHABLE` — health check failed
   - `REACHABLE` — health + MCP OAuth metadata OK (not a live MCP session)
   - `CONNECTED` — **not claimed** until a real MCP tools/list succeeds

## Credentials cheat-sheet

| Integration | Where credentials live | Typical auth |
|---|---|---|
| WhatsApp Business | Activepieces connection | Meta Cloud API token |
| Gmail / Google Workspace | Activepieces connection | Google OAuth |
| Telegram | Activepieces connection | BotFather token |
| GitHub | Activepieces connection | OAuth / fine-grained PAT |
| Slack | Activepieces connection | Slack OAuth app |
| Notion | Activepieces connection | Integration token / OAuth |

AYAT may store only the Activepieces **base URL**, optional **platform API key**,
and optional **inbound webhook secret** (via `secretstore`).

## Sensitive actions

Outbound send/delete/publish-style actions require AYAT approval before a
webhook is fired to an Activepieces flow. Configure a Webhook-trigger flow per
integration you want AYAT to invoke.

## Production

Use Activepieces' official PostgreSQL + Redis compose (`curl -fsSL https://get.activepieces.com | sh`).
Do not treat the hobby compose as multi-instance production.
