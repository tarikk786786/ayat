# system_health_routine (v1.0.6)

**Category:** Learned
**Purpose:** System Health Routine
**Permissions:** read

## Instructions
---
name: system_health_routine
version: 1.0.0
triggers: ["health", "telemetry"]
tools: ["system_telemetry"]
permissions: ["read"]
---

# System Health Routine

**Purpose:** Check system telemetry and summarize for Tarik

## Procedure
1. Call system_telemetry
2. Summarize in AYAT feminine voice

## Validation Test
- Verify tools `system_telemetry` execute without errors.
