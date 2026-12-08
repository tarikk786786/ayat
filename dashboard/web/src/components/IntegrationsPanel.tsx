import React, { useEffect, useState } from 'react'
import { Check, Link2, Plug, RefreshCw, Shield, X } from 'lucide-react'

interface CommonProps {
  authHeaders: () => HeadersInit
  onError: (msg: string) => void
}

export const IntegrationsPanel: React.FC<CommonProps> = ({ authHeaders, onError }) => {
  const [data, setData] = useState<any>(null)
  const [baseUrl, setBaseUrl] = useState('http://localhost:8080')
  const [mcpPath, setMcpPath] = useState('/mcp/platform')
  const [projectId, setProjectId] = useState('')
  const [apiKey, setApiKey] = useState('')
  const [webhookSecret, setWebhookSecret] = useState('')
  const [enabled, setEnabled] = useState(false)
  const [busy, setBusy] = useState(false)

  const load = async () => {
    try {
      const r = await fetch('/api/integrations', { headers: authHeaders() })
      if (!r.ok) throw new Error(`Integrations HTTP ${r.status}`)
      const d = await r.json()
      setData(d)
      const g = d.gateway || {}
      if (g.base_url) setBaseUrl(g.base_url)
      if (g.mcp_path) setMcpPath(g.mcp_path)
      if (typeof g.enabled === 'boolean') setEnabled(g.enabled)
      if (g.project_id) setProjectId(g.project_id)
    } catch (e: any) {
      onError(e.message)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const save = async () => {
    setBusy(true)
    onError('')
    try {
      const body: Record<string, unknown> = {
        enabled,
        base_url: baseUrl,
        mcp_path: mcpPath,
        project_id: projectId,
      }
      if (apiKey.trim()) body.api_key = apiKey.trim()
      if (webhookSecret.trim()) body.webhook_secret = webhookSecret.trim()
      const r = await fetch('/api/integrations/config', {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify(body),
      })
      if (!r.ok) throw new Error(`Save HTTP ${r.status}`)
      setApiKey('')
      setWebhookSecret('')
      await load()
    } catch (e: any) {
      onError(e.message)
    } finally {
      setBusy(false)
    }
  }

  const probe = async () => {
    setBusy(true)
    try {
      const r = await fetch('/api/integrations/probe', { method: 'POST', headers: authHeaders() })
      if (!r.ok) throw new Error(`Probe HTTP ${r.status}`)
      await load()
    } catch (e: any) {
      onError(e.message)
    } finally {
      setBusy(false)
    }
  }

  const resolve = async (id: string, approve: boolean) => {
    try {
      const r = await fetch(`/api/integrations/approvals/${encodeURIComponent(id)}`, {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify({ approve, execute: approve }),
      })
      if (!r.ok) throw new Error(`Approval HTTP ${r.status}`)
      await load()
    } catch (e: any) {
      onError(e.message)
    }
  }

  const gateway = data?.gateway || {}
  const pieces = data?.pieces || []
  const pending = data?.activity?.pending_approvals || []
  const runs = data?.activity?.flow_runs?.runs || []
  const audit = data?.activity?.ayat_audit || []
  const statusColor =
    gateway.status === 'REACHABLE'
      ? '#38B889'
      : gateway.status === 'DISABLED'
        ? '#8E9994'
        : gateway.status === 'UNREACHABLE'
          ? '#D9534F'
          : '#D9A441'

  return (
    <div style={{ display: 'grid', gap: 12 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
        <h2 style={{ margin: 0, color: '#C5A46D', fontSize: 16 }}>
          <Plug size={14} style={{ marginRight: 6 }} />
          Integrations Gateway · Activepieces
        </h2>
        <div style={{ display: 'flex', gap: 6 }}>
          <button onClick={probe} disabled={busy} style={btnStyle('#171A1E', '#C5A46D')}>
            <RefreshCw size={12} /> Probe
          </button>
          <button onClick={save} disabled={busy} style={btnStyle('#C5A46D', '#171A1E')}>
            Save
          </button>
        </div>
      </div>

      <div style={{ padding: 10, borderRadius: 6, background: '#171A1E', border: '1px solid rgba(197,164,109,0.25)', fontSize: 12 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8, flexWrap: 'wrap' }}>
          <span>
            Status:{' '}
            <b style={{ color: statusColor }}>{String(gateway.status || 'UNKNOWN')}</b>
            {gateway.has_api_key ? ' · API key set' : ' · no API key'}
          </span>
          <label style={{ display: 'flex', alignItems: 'center', gap: 6, cursor: 'pointer' }}>
            <input type="checkbox" checked={enabled} onChange={(e) => setEnabled(e.target.checked)} />
            Enable gateway
          </label>
        </div>
        <p style={{ margin: '8px 0 0', color: '#8E9994', fontSize: 11 }}>
          {gateway.honesty ||
            'REACHABLE means Activepieces health + MCP OAuth metadata responded. CONNECTED is never claimed without a live MCP session.'}
        </p>
      </div>

      <div style={{ display: 'grid', gap: 6, gridTemplateColumns: '1fr 1fr', alignItems: 'center' }}>
        <input value={baseUrl} onChange={(e) => setBaseUrl(e.target.value)} placeholder="Activepieces base URL" style={inputStyle} />
        <input value={mcpPath} onChange={(e) => setMcpPath(e.target.value)} placeholder="MCP path (/mcp/platform)" style={inputStyle} />
        <input value={projectId} onChange={(e) => setProjectId(e.target.value)} placeholder="Project id (for live connections)" style={inputStyle} />
        <input value={apiKey} onChange={(e) => setApiKey(e.target.value)} placeholder={gateway.has_api_key ? 'API key (leave blank to keep)' : 'Platform API key'} type="password" style={inputStyle} />
        <input value={webhookSecret} onChange={(e) => setWebhookSecret(e.target.value)} placeholder={gateway.has_webhook_secret ? 'Webhook secret (leave blank to keep)' : 'Inbound webhook secret'} type="password" style={{ ...inputStyle, gridColumn: '1 / -1' }} />
      </div>

      <div style={{ fontSize: 11, color: '#C7C0B0' }}>
        Connect apps in Activepieces UI:{' '}
        <a href={gateway.connect_ui_url || `${baseUrl}/connections`} target="_blank" rel="noreferrer" style={{ color: '#38B889' }}>
          <Link2 size={11} /> Connections
        </a>
        {' · '}
        MCP URL: <code style={{ color: '#C5A46D' }}>{gateway.mcp_url || `${baseUrl}${mcpPath}`}</code>
      </div>

      <h3 style={{ margin: '4px 0 0', color: '#C5A46D', fontSize: 13 }}>Authorised integrations</h3>
      <div style={{ display: 'grid', gap: 6, maxHeight: 220, overflowY: 'auto' }}>
        {pieces.map((p: any) => (
          <div key={p.id} style={{ padding: 8, borderRadius: 6, background: '#171A1E', fontSize: 11, display: 'flex', justifyContent: 'space-between', gap: 8 }}>
            <div>
              <b style={{ color: '#F7F2E7' }}>{p.display_name}</b>
              <div style={{ color: '#8E9994' }}>{p.auth} · {p.credentials_hint}</div>
            </div>
            <div style={{ textAlign: 'right' }}>
              <div style={{ color: p.connection_status === 'ACTIVE' ? '#38B889' : '#D9A441' }}>{p.connection_status}</div>
              {p.sensitive ? (
                <div style={{ color: '#C5A46D', display: 'flex', alignItems: 'center', gap: 3, justifyContent: 'flex-end' }}>
                  <Shield size={10} /> approval
                </div>
              ) : null}
            </div>
          </div>
        ))}
        {!pieces.length && <div style={{ fontSize: 11, color: '#8E9994' }}>Enable &amp; probe the gateway to load the curated catalogue.</div>}
      </div>

      <h3 style={{ margin: '4px 0 0', color: '#C5A46D', fontSize: 13 }}>Pending approvals</h3>
      <div style={{ display: 'grid', gap: 6 }}>
        {pending.map((a: any) => (
          <div key={a.id} style={{ padding: 8, borderRadius: 6, background: '#171A1E', fontSize: 11, display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
            <span>
              <b>{a.piece_id}</b> / {a.action} · {a.id}
            </span>
            <span style={{ display: 'flex', gap: 4 }}>
              <button onClick={() => resolve(a.id, true)} style={btnStyle('#38B889', '#171A1E')}>
                <Check size={11} /> Approve
              </button>
              <button onClick={() => resolve(a.id, false)} style={btnStyle('#D9534F', '#171A1E')}>
                <X size={11} /> Deny
              </button>
            </span>
          </div>
        ))}
        {!pending.length && <div style={{ fontSize: 11, color: '#8E9994' }}>No pending sensitive actions.</div>}
      </div>

      <h3 style={{ margin: '4px 0 0', color: '#C5A46D', fontSize: 13 }}>Activity</h3>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
        <div style={{ padding: 8, borderRadius: 6, background: '#171A1E', fontSize: 10, maxHeight: 140, overflowY: 'auto' }}>
          <b style={{ color: '#C5A46D' }}>Activepieces flow runs</b>
          {(runs || []).slice(0, 8).map((r: any) => (
            <div key={r.id} style={{ marginTop: 4, color: '#C7C0B0' }}>
              {r.status} · {r.flow_id || r.id}
            </div>
          ))}
          {!runs.length && <div style={{ marginTop: 4, color: '#8E9994' }}>No runs (needs API key + project id + live instance).</div>}
        </div>
        <div style={{ padding: 8, borderRadius: 6, background: '#171A1E', fontSize: 10, maxHeight: 140, overflowY: 'auto' }}>
          <b style={{ color: '#C5A46D' }}>AYAT audit</b>
          {(audit || []).slice(0, 8).map((e: any) => (
            <div key={e.id || `${e.ts}-${e.topic}`} style={{ marginTop: 4, color: '#C7C0B0' }}>
              {e.topic} · {e.ts}
            </div>
          ))}
          {!audit.length && <div style={{ marginTop: 4, color: '#8E9994' }}>No integration audit events yet.</div>}
        </div>
      </div>
    </div>
  )
}

const inputStyle: React.CSSProperties = {
  padding: 6,
  borderRadius: 6,
  background: '#171A1E',
  color: '#F7F2E7',
  border: '1px solid rgba(197,164,109,0.3)',
  fontSize: 12,
}

function btnStyle(bg: string, color: string): React.CSSProperties {
  return {
    padding: '5px 10px',
    borderRadius: 6,
    background: bg,
    color,
    border: bg === '#171A1E' ? '1px solid rgba(197,164,109,0.35)' : 'none',
    fontWeight: 700,
    cursor: 'pointer',
    fontSize: 11,
    display: 'inline-flex',
    alignItems: 'center',
    gap: 4,
  }
}
