// services/ayatClient.ts — Typed AYAT Backend REST & WebSocket Client

export class AyatClient {
  private baseUrl: string
  private token: string

  constructor(baseUrl = '', token = '') {
    this.baseUrl = baseUrl.replace(/\/$/, '')
    this.token = token
  }

  setConfig(baseUrl: string, token: string) {
    this.baseUrl = baseUrl.replace(/\/$/, '')
    this.token = token
  }

  getHeaders(): HeadersInit {
    const h: Record<string, string> = { 'Content-Type': 'application/json' }
    if (this.token) h['Authorization'] = `Bearer ${this.token}`
    return h
  }

  async request<T = any>(path: string, init: RequestInit = {}): Promise<T> {
    const url = `${this.baseUrl}${path}`
    const res = await fetch(url, {
      ...init,
      headers: { ...this.getHeaders(), ...(init.headers || {}) },
    })
    const data = await res.json().catch(() => ({}))
    if (!res.ok) {
      throw new Error(data?.error || `HTTP ${res.status} on ${path}`)
    }
    return data as T
  }

  get<T = any>(path: string): Promise<T> {
    return this.request<T>(path, { method: 'GET' })
  }

  post<T = any>(path: string, body: any = {}): Promise<T> {
    return this.request<T>(path, { method: 'POST', body: JSON.stringify(body) })
  }

  del<T = any>(path: string): Promise<T> {
    return this.request<T>(path, { method: 'DELETE' })
  }

  gatewayHealth<T = any>(): Promise<T> {
    return this.get<T>('/api/gateway')
  }

  gatewayRefresh<T = any>(): Promise<T> {
    return this.post<T>('/api/gateway/refresh', {})
  }

  gatewayTools<T = any>(domain = '', agentRole = 'owner'): Promise<T> {
    const q = new URLSearchParams()
    if (domain) q.set('domain', domain)
    if (agentRole) q.set('agent_role', agentRole)
    const qs = q.toString()
    return this.get<T>(`/api/gateway/tools${qs ? `?${qs}` : ''}`)
  }

  gatewayInvoke<T = any>(tool: string, args: Record<string, any> = {}, approvalId = ''): Promise<T> {
    return this.post<T>('/api/gateway/invoke', { tool, arguments: args, approval_id: approvalId })
  }

  gatewaySubmitTask<T = any>(tool: string, args: Record<string, any> = {}, approvalId = ''): Promise<T> {
    return this.post<T>('/api/gateway/tasks', { tool, arguments: args, approval_id: approvalId })
  }

  gatewayTasks<T = any>(limit = 30): Promise<T> {
    return this.get<T>(`/api/gateway/tasks?limit=${limit}`)
  }

  gatewayCancelTask<T = any>(runId: string): Promise<T> {
    return this.post<T>(`/api/gateway/tasks/${encodeURIComponent(runId)}/cancel`, {})
  }

  gatewayApprovals<T = any>(limit = 40): Promise<T> {
    return this.get<T>(`/api/gateway/approvals?limit=${limit}`)
  }

  gatewayDecideApproval<T = any>(approvalId: string, approve: boolean): Promise<T> {
    return this.post<T>(`/api/gateway/approvals/${encodeURIComponent(approvalId)}/${approve ? 'approve' : 'reject'}`, {})
  }

  gatewayLogs<T = any>(limit = 50): Promise<T> {
    return this.get<T>(`/api/gateway/logs?limit=${limit}`)
  }
}
