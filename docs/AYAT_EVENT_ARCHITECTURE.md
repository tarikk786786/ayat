# AYAT — Event Architecture

## Current

- `core/event_bus.publish(topic, source, payload)` → SQLite `system_events` + in-process subscribers
- `backend_intelligence` keeps an in-memory trace ring (≈200) with `X-Trace-Id`
- ORIN `audit_events` table for policy decisions
- Desktop `log_event` / activity log

Topics sketched in ORIN (`HERMES_EVENT_TOPICS`) are **declared**, not fully emitted everywhere.

## Target event schema

| Field | Required |
|---|---|
| `event_id` | yes |
| `ts` | yes |
| `correlation_id` | yes |
| `execution_id` / `task_id` | when applicable |
| `component` | yes |
| `type` | yes |
| `status` | yes |
| `safe_metadata` | redacted |

## Emit on

user requests, model selection, latency, agent delegation, tool calls, MCP activity, automation status, voice state changes, memory ops, permission decisions, approvals, resource snapshots, errors/recovery.

## Observability stack decision

Prefer extending **event_bus + backend_intelligence** first. Evaluate OpenTelemetry exporter and Langfuse/Phoenix/Opik only when correlation across processes needs it. Do not run Grafana/Prometheus by default on ECO profile.

## Self-improvement loop

DASH detects repeated failures / unhealthy providers and **proposes** patches; never auto-changes security policy or deploys without approval.
