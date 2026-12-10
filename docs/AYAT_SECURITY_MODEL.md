# AYAT — Security Model

## Current strengths

- Bearer auth on dashboard APIs; login throttling
- Secret redaction helpers; observability export redacts tokens
- Destructive tool name gate in `BrainOrchestrator`
- Smart-home sensitive services document APPROVAL_REQUIRED
- Path slug sanitization in capability factory

## Current weaknesses (main)

- Client-supplied `approved` boolean trusted on tasks, smart-home, terminal, capability adapt
- Task approve endpoint flips status without re-authz policy binding or dispatch audit detail
- MCP/automation statuses overstate readiness
- No centralized risk taxonomy shared by all surfaces
- Prompt-injection hardening incomplete for tool results (some `outcome.untrusted` usage exists)

## Target policy

### Risk levels

| Level | Examples | Gate |
|---|---|---|
| LOW | Read-only status, list files in workspace | Allow if authenticated |
| MEDIUM | Reversible writes, non-destructive automation | Soft confirm / session grant |
| HIGH | External messages, broad file edits, installs | Explicit approval record |
| CRITICAL | Payments, credentials, destructive delete, security settings | Explicit approval + optional step-up |

### Rules

1. Never trust model- or client-generated approval flags.  
2. Approvals are server-side rows bound to `execution_id` + action hash.  
3. Re-approval required if action parameters change.  
4. SSRF: block link-local/metadata IPs for server-side fetches.  
5. Path traversal: resolve under workspace roots.  
6. Command restrictions for terminal (expand existing guards).  
7. Rate limits retained and applied per sensitive route.  
8. Secrets via `secretstore` / config_manager — never logs.  
9. Dependency scanning (Gitleaks/Trivy/Semgrep) in CI later — optional local.  
10. Backup/restore already partially present — include in recovery drills.

## Immediate Phase C fixes

- Force `approved=False` on create routes; dedicated approve endpoints  
- Serialize approval transitions  
- Classify task title + action (disguised destructive text)  
- Audit every decision to `audit_events` / event_bus  
