# AYAT — MCP Architecture

## Current (honest)

`core/ayat_store` seeds MCP rows as `REGISTERED` / `INTERNAL` only. APIs support list/register/toggle. **There is still no general MCP protocol client** (no initialize, tools/list, tools/call, session lifecycle) for arbitrary servers.

**Activepieces gateway (Phase 1):** `core/integrations/` probes a self-hosted Activepieces instance (`/api/v1/health` + OAuth discovery), upserts catalogue id `mcp_activepieces`, and may label it `REACHABLE` — never `CONNECTED` without a live MCP session. See `docs/AYAT_ACTIVEPIECES_INTEGRATIONS.md`.

GUI MCP page + Integrations dashboard reflect these honest labels.

## Target

Real MCP client manager (evaluate **official MCP Python SDK** first; ToolHive/Inspector as ops aids).

Requirements:

- stdio + SDK-supported HTTP transports
- discovery, schema validation, invoke, cancel/timeouts
- connection + health checks
- permission enforcement via ORIN
- audit each invocation on ExecutionRecord / event_bus
- process isolation for stdio servers
- secrets not logged

Status rules:

| Status | Meaning |
|---|---|
| REGISTERED | Row exists |
| CONNECTING | Handshake in progress |
| CONNECTED | Initialize + health OK |
| DEGRADED | Connected but failing probes |
| DISABLED | User off |
| ERROR | Handshake/tool failure |

UI must not display CONNECTED until health succeeds.

## Migration

1. Add `core/mcp/client_manager.py`  
2. Change seed statuses to `REGISTERED`  
3. Background health optional under BALANCED/HIGH profiles only  
4. Keep internal “AYAT Core Tools” as **non-MCP** action bridge labeled honestly  
