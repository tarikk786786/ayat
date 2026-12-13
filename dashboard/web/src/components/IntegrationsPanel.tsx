import React, { useEffect, useState } from 'react'
import { Check, Link2, Plug, RefreshCw, Shield, X } from 'lucide-react'

interface CommonProps {
  authHeaders: () => HeadersInit
  onError: (msg: string) => void
}

type ProviderId = 'activepieces' | 'open_connector' | 'nango' | 'composio'

const PROVIDER_TABS: { id: ProviderId; label: string }[] = [
  { id: 'activepieces', label: 'Activepieces' },
  { id: 'open_connector', label: 'OpenConnector' },
  { id: 'nango', label: 'Nango' },
  { id: 'composio', label: 'Composio' },
]

export const IntegrationsPanel: React.FC<CommonProps> = ({ authHeaders, onError }) => {
  const [data, setData] = useState<any>(null)
  const [tab, setTab] = useState<ProviderId>('activepieces')
  const [baseUrl, setBaseUrl] = useState('')
  const [mcpPath, setMcpPath] = useState('')
  const [mcpUrl, setMcpUrl] = useState('')
  const [projectId, setProjectId] = useState('')
  const [secret, setSecret] = useState('')
  const [webhookSecret, setWebhookSecret] = useState('')
  const [enabled, setEnabled] = useState(false)
  const [busy, setBusy] = useState(false)

  const providerRow = (data?.providers || []).find((p: any) => p.provider === tab) || {}
  const gateway = data?.gateway || {}

  const load = async () => {
    try {
      const r = await fetch('/api/integrations', { headers: authHeaders() })
      if (!r.ok) throw new Error(`Integrations HTTP ${r.status}`)
      const d = await r.json()
      setData(d)
    } catch (e: any) {
      onError(e.message)
    }
  }

  useEffect(() => {
    load()
  }, [])

  useEffect(() => {
    const row = (data?.providers || []).find((p: any) => p.provider === tab) || {}
    setEnabled(Boolean(row.enabled ?? row.detail?.enabled))
    setBaseUrl(String(row.base_url || row.detail?.base_url || ''))
    setMcpPath(String(row.mcp_path || row.detail?.mcp_path || (tab === 'activepieces' ? '/mcp/platform' : '/mcp')))
    setMcpUrl(String(row.mcp_url || ''))
    setProjectId(String(row.project_id || row.detail?.project_id || ''))
    setSecret('')
    setWebhookSecret('')
  }, [tab, data])

  const save = async () => {
    setBusy(true)
    onError('')
    try {
      const body: Record<string, unknown> = { provider: tab, enabled, base_url: baseUrl }
      if (tab === 'activepieces') {
        body.mcp_path = mcpPath
        body.project_id = projectId
        if (secret.trim()) body.api_key = secret.trim()
        if (webhookSecret.trim()) body.webhook_secret = webhookSecret.trim()
      } else if (tab === 'open_connector') {
        body.mcp_path = mcpPath
        if (secret.trim()) body.runtime_token = secret.trim()
      } else if (tab === 'nango') {
        body.mcp_url = mcpUrl
        if (secret.trim()) body.secret_key = secret.trim()
      } else if (tab === 'composio') {
        body.mcp_url = mcpUrl
        if (secret.trim()) body.api_key = secret.trim()
      }
      const r = await fetch('/api/integrations/config', {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify(body),
      })
      if (!r.ok) throw new Error(`Save HTTP ${r.status}`)
      setSecret('')
      setWebhookSecret('')
      await load()
    } catch (e: any) {
      onError(e.message)
    } finally {
      setBusy(false)
    }
  }

  const probe = async (all = false) => {
    setBusy(true)
    try {
      const r = await fetch('/api/integrations/probe', {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify(all ? {} : { provider: tab }),
      })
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

  const pieces = data?.pieces || []
  const pending = data?.activity?.pending_approvals || []
  const runs = data?.activity?.flow_runs?.runs || []
  const audit = data?.activity?.ayat_audit || []
  const status = String(providerRow.status || (tab === 'activepieces' ? gateway.status : 'UNKNOWN'))
  const statusColor =
    status === 'REACHABLE' ? '#38B889' : status === 'DISABLED' ? '#8E9994' : status === 'UNREACHABLE' ? '#D9534F' : '#D9A441'
  const meta = providerRow.meta || (data?.provider_registry || []).find((m: any) => m.id === tab) || {}
  const honesty = providerRow.note || providerRow.honesty || meta.honesty || gateway.honesty || ''

  return (
    <div style={{ display: 'grid', gap: 12 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
        <h2 style={{ margin: 0, color: '#C5A46D', fontSize: 16 }}>
          <Plug size={14} style={{ marginRight: 6 }} />
          Integrations Gateway
        </h2>
        <div style={{ display: 'flex', gap: 6 }}>
          <button onClick={() => probe(true)} disabled={busy} style={btnStyle('#171A1E', '#C5A46D')}>
            <RefreshCw size={12} /> Probe all
          </button>
          <button onClick={() => probe(false)} disabled={busy} style={btnStyle('#171A1E', '#C5A46D')}>
            Probe
          </button>
          <button onClick={save} disabled={busy} style={btnStyle('#C5A46D', '#171A1E')}>
            Save
          </button>
        </div>
      </div>

      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
        {PROVIDER_TABS.map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            style={{
              ...btnStyle(tab === t.id ? '#38B889' : '#171A1E', tab === t.id ? '#171A1E' : '#C5A46D'),
              border: '1px solid rgba(197,164,109,0.35)',
            }}
          >
            {t.label}
          </button>
        ))}
      </div>

      <div style={{ padding: 10, borderRadius: 6, background: '#171A1E', border: '1px solid rgba(197,164,109,0.25)', fontSize: 12 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8, flexWrap: 'wrap' }}>
          <span>
            {meta.display_name || tab} · Status: <b style={{ color: statusColor }}>{status}</b>
            {meta.open_source === true || meta.open_source === 'sdk_only' ? (
              <span style={{ color: '#8E9994' }}> · OSS: {String(meta.open_source)}</span>
            ) : null}
            {meta.managed_runtime ? <span style={{ color: '#D9A441' }}> · managed runtime</span> : null}
          </span>
          <label style={{ display: 'flex', alignItems: 'center', gap: 6, cursor: 'pointer' }}>
            <input type="checkbox" checked={enabled} onChange={(e) => setEnabled(e.target.checked)} />
            Enable
          </label>
        </div>
        <p style={{ margin: '8px 0 0', color: '#8E9994', fontSize: 11 }}>{honesty}</p>
        {meta.github ? (
          <a href={meta.github} target="_blank" rel="noreferrer" style={{ color: '#38B889', fontSize: 11 }}>
            {meta.github}
          </a>
        ) : null}
      </div>

      <div style={{ display: 'grid', gap: 6, gridTemplateColumns: '1fr 1fr' }}>
        <input value={baseUrl} onChange={(e) => setBaseUrl(e.target.value)} placeholder="Base URL" style={inputStyle} />
        {tab === 'activepieces' || tab === 'open_connector' ? (
          <input value={mcpPath} onChange={(e) => setMcpPath(e.target.value)} placeholder="MCP path" style={inputStyle} />
        ) : (
          <input value={mcpUrl} onChange={(e) => setMcpUrl(e.target.value)} placeholder="MCP URL (optional / management)" style={inputStyle} />
        )}
        {tab === 'activepieces' ? (
          <input value={projectId} onChange={(e) => setProjectId(e.target.value)} placeholder="Project id" style={inputStyle} />
        ) : (
          <div />
        )}
        <input
          value={secret}
          onChange={(e) => setSecret(e.target.value)}
          type="password"
          placeholder={
            tab === 'open_connector'
              ? 'Runtime token (optional)'
              : tab === 'nango'
                ? 'Nango secret key'
                : tab === 'composio'
                  ? 'Composio API key'
                  : 'API key (optional)'
          }
          style={inputStyle}
        />
        {tab === 'activepieces' ? (
          <input
            value={webhookSecret}
            onChange={(e) => setWebhookSecret(e.target.value)}
            type="password"
            placeholder="Inbound webhook secret"
            style={{ ...inputStyle, gridColumn: '1 / -1' }}
          />
        ) : null}
      </div>

      {tab === 'activepieces' ? (
        <>
          <div style={{ fontSize: 11, color: '#C7C0B0' }}>
            Connect apps in Activepieces:{' '}
            <a href={gateway.connect_ui_url || `${baseUrl}/connections`} target="_blank" rel="noreferrer" style={{ color: '#38B889' }}>
              <Link2 size={11} /> Connections
            </a>
          </div>
          <h3 style={{ margin: '4px 0 0', color: '#C5A46D', fontSize: 13 }}>Authorised integrations</h3>
          <div style={{ display: 'grid', gap: 6, maxHeight: 200, overflowY: 'auto' }}>
            {pieces.map((p: any) => (
              <div key={p.id} style={{ padding: 8, borderRadius: 6, background: '#171A1E', fontSize: 11, display: 'flex', justifyContent: 'space-between', gap: 8 }}>
                <div>
                  <b style={{ color: '#F7F2E7' }}>{p.display_name}</b>
                  <div style={{ color: '#8E9994' }}>{p.auth}</div>
                </div>
                <div style={{ textAlign: 'right', color: p.connection_status === 'ACTIVE' ? '#38B889' : '#D9A441' }}>
                  {p.connection_status}
                  {p.sensitive ? (
                    <div style={{ color: '#C5A46D', display: 'flex', alignItems: 'center', gap: 3, justifyContent: 'flex-end' }}>
                      <Shield size={10} /> approval
                    </div>
                  ) : null}
                </div>
              </div>
            ))}
          </div>
          <h3 style={{ margin: '4px 0 0', color: '#C5A46D', fontSize: 13 }}>Pending approvals</h3>
          <div style={{ display: 'grid', gap: 6 }}>
            {pending.map((a: any) => (
              <div key={a.id} style={{ padding: 8, borderRadius: 6, background: '#171A1E', fontSize: 11, display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
                <span>
                  <b>{a.piece_id}</b> / {a.action}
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
            <div style={{ padding: 8, borderRadius: 6, background: '#171A1E', fontSize: 10, maxHeight: 120, overflowY: 'auto' }}>
              <b style={{ color: '#C5A46D' }}>Flow runs</b>
              {(runs || []).slice(0, 6).map((r: any) => (
                <div key={r.id} style={{ marginTop: 4, color: '#C7C0B0' }}>
                  {r.status} · {r.flow_id || r.id}
                </div>
              ))}
            </div>
            <div style={{ padding: 8, borderRadius: 6, background: '#171A1E', fontSize: 10, maxHeight: 120, overflowY: 'auto' }}>
              <b style={{ color: '#C5A46D' }}>AYAT audit</b>
              {(audit || []).slice(0, 6).map((e: any) => (
                <div key={e.id || `${e.ts}-${e.topic}`} style={{ marginTop: 4, color: '#C7C0B0' }}>
                  {e.topic} · {e.ts}
                </div>
              ))}
            </div>
          </div>
        </>
      ) : (
        <div style={{ padding: 10, borderRadius: 6, background: '#171A1E', fontSize: 11, color: '#C7C0B0' }}>
          <p style={{ marginTop: 0 }}>
            Optional adapter. OAuth for apps stays inside {meta.display_name || tab}; AYAT only stores gateway URL + optional secrets via secretstore.
          </p>
          {tab === 'composio' && (
            <p style={{ color: '#D9A441' }}>
              Composio’s managed runtime is not fully open-source. Use only if you accept a hosted/enterprise backend; prefer Activepieces / OpenConnector / Nango for OSS self-host.
            </p>
          )}
          {tab === 'open_connector' && providerRow.health?.mcp_tools && (
            <div>MCP tools probe: {String(providerRow.health.mcp_tools.ok)} · OpenAPI: {String(providerRow.health.openapi?.ok)}</div>
          )}
          {tab === 'nango' && (
            <div>
              Listed integrations: {(providerRow.integrations?.integrations || []).length}
              {!providerRow.mcp_url && <div style={{ color: '#D9A441' }}>Set Management MCP URL for REACHABLE MCP surface.</div>}
            </div>
          )}
          {tab === 'composio' && (
            <div>
              Toolkits preview: {(providerRow.toolkits_preview || []).map((t: any) => t.slug || t.name).filter(Boolean).slice(0, 8).join(', ') || '—'}
            </div>
          )}
          {providerRow.connect_ui_url ? (
            <a href={providerRow.connect_ui_url} target="_blank" rel="noreferrer" style={{ color: '#38B889' }}>
              Open provider UI
            </a>
          ) : null}
        </div>
      )}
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
