# Events and Observability (`core/event_bus.py` & `core/backend_intelligence.py`)

## 1. Unified Event Contract

Every runtime event emitted via `core.event_bus.publish(...)` captures:
- `event_id`: Unique `evt_<hex>` identifier
- `ts`: ISO-8601 local timestamp
- `topic`: Hierarchical event topic (e.g. `ayat.brain.route`, `ayat.permission.changed`, `evolve.discovered`)
- `component` (`source`): Originating subsystem
- `action`: Concrete operation performed
- `status`: `ok`, `error`, `cancelled`, `awaiting_approval`, etc.
- `duration_ms`: Operation duration when measured
- `provider`: Model/API/voice provider name if applicable
- `task_id`: Linked ORIN / TaskEngine task ID
- `conversation_id`: Active conversation ID
- `approval_state`: `none`, `prompt`, `granted`, `denied`, `revoked`, etc.
- `error`: Redacted error string
- `summary`: Redacted human-readable summary

Events are persisted into `memory/ayat_os.db` (`unified_events` + backward-compatible `system_events`), held in a bounded in-memory ring (`250` items), and pushed synchronously to registered subscribers (including WebSocket/UI streams).

## 2. HTTP Tracing & Snapshot APIs

- `dashboard/server.py` assigns `X-Trace-Id` to every HTTP request and records latency/status in `core.backend_intelligence.record_trace()` (200-entry ring buffer).
- Endpoints: `/api/events`, `/api/observability/architecture`, `/api/observability/traces`, `/api/observability/databases`, `/api/observability/routes`, `/api/observability/system`, `/api/observability/export`.
- All traces and diagnostic exports pass through `redact_secrets()`.
