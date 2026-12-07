---
name: ayat-backend-visual-intelligence
description: AYAT Backend Visual Intelligence, OpenTelemetry-compatible request tracing, SQLite Database Explorer, Live Architecture Map, and Redacted Diagnostic Export.
---

# AYAT Backend Visual Intelligence

## Instrumentation & Truthfulness Rules
1. Every node and edge in the Architecture Map must map to an actual module, database, provider, or observed HTTP trace.
2. Never fabricate metrics; report `UNAVAILABLE` when a hardware sensor or external service is absent.
3. Keep Database Explorer strictly read-only by default; redact all secrets from traces and diagnostic exports.
4. Make observability failure independent from application availability (never crash a request if telemetry fails).
