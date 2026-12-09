# AYAT — Agent Architecture

## Current state (`main`)

- `core/orin_control_plane.SPECIALIST_AGENTS` declares ORIN, NOVA, VESK, LUMA, KIRA, DASH, LOOP as frozen dataclasses.
- No runtime workers, message buses between agents, or tool allow-lists enforced per agent.
- `agents/general.md` and `agents/researcher.md` are TaskEngine profiles used by desktop background tasks — **not** wired to ORIN IDs.
- Dashboard `/api/agents` returns the static specialist list + recent ORIN task rows.

## Target state

ORIN is the only agent that accepts user/system goals. Specialists are **profiles** invoked by ORIN with:

- responsibilities
- input/output JSON contracts
- allowed models / tools
- permission ceiling (`max_autonomy_level`)
- timeout + resource limits
- mandatory error + observability hooks
- tests

Agents cannot self-escalate permissions.

## Mapping product brief → code

| Brief name | Brief role | Current code ID/role | Action |
|---|---|---|---|
| ORIN | Control | ORIN coordinator | Elevate to façade |
| NOVA | Reasoning/planning | NOVA research | Split: NOVA=reason; keep research alias |
| VESK | Tools/browser/OS | VESK execution | Keep |
| LUMA | Memory/knowledge | LUMA vision (conflict) | Rename carefully with aliases |
| KIRA | Research | KIRA personal AI (conflict) | Reassign with aliases |
| DASH | Health | DASH monitoring | Keep |
| LOOP | Automation | LOOP automation | Wire real executor |

Compatibility: accept both old and new role strings during migration.

## Invocation pattern

```text
ORIN.plan → AgentSpec → TaskEngine profile or inline tool round
         → result schema validate → ORIN.verify
```

## Tests required

- Specialist cannot call tools outside allow-list
- Unknown agent rejected
- Delegation recorded on ExecutionRecord
- Timeout kills / cancels work
