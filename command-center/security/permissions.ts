// security/permissions.ts — Permission Policy & Approval Classification

export type RiskLevel = 'observe' | 'routine' | 'controlled' | 'sensitive'

export interface PermissionCheck {
  action: string
  risk: RiskLevel
  requiresApproval: boolean
  reason: string
}

const SENSITIVE_KEYWORDS = ['delete', 'remove', 'rm ', 'format', 'shutdown', 'restart', 'wipe', 'install', 'uninstall', 'revoke']
const CONTROLLED_KEYWORDS = ['write', 'edit', 'save', 'rename', 'move', 'create', 'run', 'execute', 'deploy']

export function classifyAction(action: string): PermissionCheck {
  const lower = (action || '').toLowerCase()
  if (SENSITIVE_KEYWORDS.some((k) => lower.includes(k))) {
    return {
      action,
      risk: 'sensitive',
      requiresApproval: true,
      reason: 'Sensitive or destructive operation requires explicit Tarik approval.',
    }
  }
  if (CONTROLLED_KEYWORDS.some((k) => lower.includes(k))) {
    return {
      action,
      risk: 'controlled',
      requiresApproval: false,
      reason: 'Controlled workspace mutation logged to audit trail.',
    }
  }
  return {
    action,
    risk: 'observe',
    requiresApproval: false,
    reason: 'Read-only observation permitted.',
  }
}
