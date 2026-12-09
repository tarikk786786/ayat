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
}
