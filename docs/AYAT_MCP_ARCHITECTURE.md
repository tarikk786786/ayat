# AYAT — MCP Architecture

## Current (honest)

`core/ayat_store` seeds three MCP catalogue rows:

| Id | Transport | Default status |
|---|---|---|
| `mcp_ayat_core` | `internal` | `INTERNAL` (AYAT action bridge — not MCP protocol) |
| `mcp_filesystem` | `stdio` | `REGISTERED` (disabled until user enables + connects) |
| `mcp_github_discovery` | `http` | `REGISTERED` (Phase D client is stdio-only) |

Phase D adds `core/mcp/client_manager.py` using the official Python MCP SDK:

- Transports: `stdio`, `streamable-http` (also accepts catalogue label `http`), and `sse`
- `POST /api/mcp/{id}/connect` — initialize + tools/list; live status becomes `CONNECTED` only on success
- `POST /api/mcp/{id}/disconnect` — clear process-local live state
- `GET /api/mcp/{id}/tools` — re-handshake and return schemas
- `POST /api/mcp/{id}/call` — invoke one tool; risk-looking names need `approved: true`
- Echo fixture: `tools/mcp_echo_server.py` (`--transport stdio|sse|streamable-http`)

CONNECTED is process-local (overlay). SQLite keeps REGISTERED/INTERNAL/DISABLED/ERROR so a restart cannot claim a live link. Sessions are short-lived per call in Phase D (no resident process pool). Catalogue `http` rows such as GitHub discovery are not MCP servers until pointed at a real MCP endpoint.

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
