import React, { useEffect, useState } from 'react'
import { CheckCircle2, KeyRound, Layers, Plug, Plus, RefreshCw, Shield, Trash2 } from 'lucide-react'

interface Props {
  authHeaders: () => HeadersInit
  onError: (msg: string) => void
}

const PAGES = [
  ['gateway', '0. FastMCP Gateway'],
  ['discover', '1. Discover'],
  ['installed', '2. Installed'],
  ['mcp', '3. MCP Servers'],
  ['api', '4. API Integrations'],
  ['local', '5. Local Plugins'],
  ['builder', '6. Custom Builder'],
  ['credentials', '7. Credentials'],
  ['permissions', '8. Permissions'],
  ['history', '9. Execution History'],
  ['diagnostics', '10. Diagnostics'],
  ['updates', '11. Updates'],
] as const

const ADD_OPTIONS = [
  ['mcp_server', 'Connect MCP Server'],
  ['openapi_spec', 'Import OpenAPI Specification'],
  ['rest_api', 'Connect REST API'],
  ['github_repo', 'Import GitHub Repository'],
  ['local_plugin', 'Install Local Plugin'],
  ['oauth_app', 'Connect OAuth Application'],
  ['custom_plugin', 'Create Custom Plugin'],
  ['local_network', 'Connect Local Network Service'],
] as const

export const PluginCenterPanel: React.FC<Props> = ({ authHeaders, onError }) => {
  const [page, setPage] = useState<string>('installed')
  const [plugins, setPlugins] = useState<any[]>([])
  const [tools, setTools] = useState<any[]>([])
  const [logs, setLogs] = useState<any[]>([])
  const [selectedId, setSelectedId] = useState<string>('')
  const [showAdd, setShowAdd] = useState(false)
  const [addKind, setAddKind] = useState<string | null>(null)
  const [name, setName] = useState('')
  const [endpoint, setEndpoint] = useState('')
  const [desc, setDesc] = useState('')
  const [specJson, setSpecJson] = useState('')
  const [credKey, setCredKey] = useState('')
  const [credVal, setCredVal] = useState('')
  const [gwHealth, setGwHealth] = useState<any>(null)
  const [gwTools, setGwTools] = useState<any[]>([])
  const [gwDomain, setGwDomain] = useState<string>('')
  const [gwResult, setGwResult] = useState<string>('')

  const load = async () => {
    try {
      const [r1, r2, r3] = await Promise.all([
        fetch('/api/plugins', { headers: authHeaders() }),
        fetch('/api/plugins/logs?limit=40', { headers: authHeaders() }),
        fetch('/api/gateway', { headers: authHeaders() }),
      ])
      if (!r1.ok) throw new Error(`Plugins HTTP ${r1.status}`)
      const d1 = await r1.json()
      setPlugins(d1.plugins || [])
      setTools(d1.tools || [])
      if (!selectedId && d1.plugins?.length) setSelectedId(d1.plugins[0].id)
      if (r2.ok) setLogs((await r2.json()).logs || [])
      if (r3.ok) {
        const g = await r3.json()
        setGwHealth(g)
        const rt = await fetch('/api/gateway/tools', { headers: authHeaders() })
        if (rt.ok) setGwTools((await rt.json()).tools || [])
      }
    } catch (e: any) {
      onError(e.message)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const install = async () => {
    if (!addKind) return
    const r = await fetch('/api/plugins/install', {
      method: 'POST',
      headers: authHeaders(),
      body: JSON.stringify({
        kind: addKind,
        name: name || addKind,
        endpoint: endpoint || 'http://127.0.0.1:8080',
        description: desc || `${addKind} integration`,
        spec_json: addKind === 'openapi_spec' ? specJson : undefined,
      }),
    })
    if (r.ok) {
      setAddKind(null)
      setShowAdd(false)
      setName('')
      setEndpoint('')
      setDesc('')
      setSpecJson('')
      load()
    }
  }

  const selected = plugins.find((p) => p.id === selectedId) || plugins[0] || null

  return (
    <div style={{ display: 'grid', gap: 10 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 8 }}>
        <h2 style={{ margin: 0, color: '#C5A46D', fontSize: 16, display: 'flex', alignItems: 'center', gap: 6 }}>
          <Plug size={16} /> PLUGINS &amp; INTEGRATIONS ({plugins.length} · {tools.length} Tools)
        </h2>
        <div style={{ display: 'flex', gap: 6 }}>
          <button onClick={load} style={{ padding: '5px 9px', borderRadius: 6, background: '#171A1E', color: '#C5A46D', border: '1px solid rgba(197,164,109,0.35)', cursor: 'pointer', fontSize: 11 }}><RefreshCw size={12} /></button>
          <button onClick={() => setShowAdd((v) => !v)} style={{ padding: '6px 12px', borderRadius: 6, background: '#C5A46D', color: '#171A1E', border: 'none', fontWeight: 700, cursor: 'pointer', fontSize: 12, display: 'inline-flex', alignItems: 'center', gap: 4 }}>
            <Plus size={14} /> Add Plugin
          </button>
        </div>
      </div>

      {showAdd && (
        <div style={{ padding: 10, borderRadius: 8, background: '#171A1E', border: '1px solid #C5A46D', display: 'grid', gap: 8 }}>
          <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
            {ADD_OPTIONS.map(([id, label]) => (
              <button key={id} onClick={() => setAddKind(id)} style={{ fontSize: 11, padding: '5px 8px', borderRadius: 5, border: '1px solid rgba(197,164,109,0.35)', background: addKind === id ? '#103B36' : '#122422', color: '#F7F2E7', cursor: 'pointer' }}>{label}</button>
            ))}
          </div>
          {addKind && (
            <div style={{ display: 'grid', gap: 6 }}>
              <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Plugin name..." style={{ padding: 6, borderRadius: 5, background: '#122422', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)' }} />
              <input value={endpoint} onChange={(e) => setEndpoint(e.target.value)} placeholder="Endpoint / Repo / Path..." style={{ padding: 6, borderRadius: 5, background: '#122422', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)' }} />
              {addKind === 'openapi_spec' && (
                <textarea value={specJson} onChange={(e) => setSpecJson(e.target.value)} rows={3} placeholder="OpenAPI JSON..." style={{ padding: 6, borderRadius: 5, background: '#122422', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)', fontFamily: 'monospace', fontSize: 11 }} />
              )}
              <button onClick={install} style={{ justifySelf: 'start', padding: '6px 12px', borderRadius: 5, background: '#38B889', color: '#171A1E', border: 'none', fontWeight: 700, cursor: 'pointer' }}>Install Plugin</button>
            </div>
          )}
        </div>
      )}

      <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap' }}>
        {PAGES.map(([id, label]) => (
          <button key={id} onClick={() => setPage(id)} style={{ fontSize: 10, padding: '4px 7px', borderRadius: 5, border: '1px solid rgba(197,164,109,0.3)', background: page === id ? '#C5A46D' : '#171A1E', color: page === id ? '#171A1E' : '#F7F2E7', fontWeight: 600, cursor: 'pointer' }}>{label}</button>
        ))}
      </div>

      {page === 'gateway' ? (
        <div style={{ display: 'grid', gap: 8 }}>
          <div style={{ padding: 8, borderRadius: 7, background: '#171A1E', border: '1px solid rgba(197,164,109,0.28)', display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 6, fontSize: 11 }}>
            <span>
              <b style={{ color: '#C5A46D' }}>{gwHealth?.gateway || 'FastMCP 4'} v{gwHealth?.version || '4.2.7'}</b> · {gwHealth?.total_tools || gwTools.length} Unified Tools · Calls {gwHealth?.metrics?.calls_total ?? 0} (OK {gwHealth?.metrics?.calls_ok ?? 0})
            </span>
            <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap' }}>
              {['', ...(gwHealth?.mounted_servers || [])].map((dom) => (
                <button key={dom || 'all'} onClick={() => setGwDomain(dom)} style={{ padding: '2px 6px', fontSize: 10, borderRadius: 4, border: '1px solid rgba(197,164,109,0.3)', background: gwDomain === dom ? '#103B36' : '#122422', color: '#F7F2E7', cursor: 'pointer' }}>
                  {dom || 'All'}
                </button>
              ))}
              <button onClick={async () => { await fetch('/api/gateway/refresh', { method: 'POST', headers: authHeaders() }); load() }} style={{ padding: '2px 7px', fontSize: 10, borderRadius: 4, background: '#C5A46D', color: '#171A1E', border: 'none', fontWeight: 700, cursor: 'pointer' }}>Sync Registry</button>
            </div>
          </div>

          {(gwHealth?.approvals || []).filter((a: any) => a.status === 'PENDING').map((a: any) => (
            <div key={a.approval_id} style={{ padding: 7, borderRadius: 6, background: '#261C12', border: '1px solid #C5A46D', fontSize: 11, display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
              <span><b>Approval Needed:</b> {a.tool_name} ({a.actor}) · {a.reason}</span>
              <div style={{ display: 'flex', gap: 4 }}>
                <button onClick={async () => { await fetch(`/api/gateway/approvals/${a.approval_id}/approve`, { method: 'POST', headers: authHeaders() }); load() }} style={{ padding: '3px 8px', background: '#38B889', color: '#171A1E', border: 'none', borderRadius: 4, fontWeight: 700, cursor: 'pointer' }}>Approve</button>
                <button onClick={async () => { await fetch(`/api/gateway/approvals/${a.approval_id}/reject`, { method: 'POST', headers: authHeaders() }); load() }} style={{ padding: '3px 8px', background: 'transparent', color: '#D9534F', border: '1px solid #D9534F', borderRadius: 4, cursor: 'pointer' }}>Reject</button>
              </div>
            </div>
          ))}

          {gwResult && (
            <pre style={{ margin: 0, padding: 8, borderRadius: 6, background: '#101417', color: '#DDE3ED', fontSize: 10, maxHeight: 110, overflow: 'auto', border: '1px solid rgba(56,184,137,0.35)' }}>{gwResult}</pre>
          )}

          <div style={{ display: 'grid', gap: 4, maxHeight: 220, overflowY: 'auto' }}>
            {gwTools.filter((t) => !gwDomain || t.domain === gwDomain).map((t) => (
              <div key={t.gateway_name} style={{ padding: 6, borderRadius: 6, background: '#171A1E', fontSize: 11, display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
                <div>
                  <b style={{ color: '#F7F2E7' }}>{t.gateway_name}</b> <span style={{ color: '#C5A46D' }}>[{t.domain}]</span> {t.sensitive && <span style={{ color: '#E09F3E' }}>[GATED]</span>}
                  <div style={{ fontSize: 10, color: '#9BA5B4' }}>{t.description}</div>
                </div>
                {Object.keys(t.parameters?.properties || {}).length === 0 && (
                  <button
                    onClick={async () => {
                      const r = await fetch('/api/gateway/invoke', { method: 'POST', headers: authHeaders(), body: JSON.stringify({ tool: t.gateway_name, arguments: {} }) })
                      setGwResult(JSON.stringify(await r.json(), null, 2))
                      load()
                    }}
                    style={{ padding: '3px 8px', borderRadius: 4, background: '#122422', color: '#38B889', border: '1px solid #38B889', fontSize: 10, cursor: 'pointer' }}
                  >
                    Run
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>
      ) : page === 'history' ? (
        <div style={{ display: 'grid', gap: 4, maxHeight: 230, overflowY: 'auto' }}>
          {logs.map((l) => (
            <div key={l.id} style={{ padding: 6, borderRadius: 5, background: '#171A1E', fontSize: 11 }}>
              <b>[{l.action}]</b> {l.plugin_id} · {l.status} · {l.detail}
            </div>
          ))}
        </div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: '190px 1fr', gap: 8 }}>
          <div style={{ display: 'grid', gap: 4, alignContent: 'start' }}>
            {plugins.map((p) => (
              <button key={p.id} onClick={() => setSelectedId(p.id)} style={{ textAlign: 'left', padding: 7, borderRadius: 6, border: '1px solid rgba(197,164,109,0.25)', background: selected?.id === p.id ? '#103B36' : '#171A1E', color: '#F7F2E7', fontSize: 11, cursor: 'pointer' }}>
                <div style={{ fontWeight: 700 }}>{p.name}</div>
                <div style={{ fontSize: 10, color: p.enabled ? '#38B889' : '#D9534F' }}>{p.connection_status}</div>
              </button>
            ))}
          </div>
          {selected && (
            <div style={{ padding: 10, borderRadius: 8, background: '#171A1E', fontSize: 11, display: 'grid', gap: 6, alignContent: 'start' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 6 }}>
                <b style={{ color: '#C5A46D', fontSize: 13 }}>{selected.name} (v{selected.version})</b>
                <div style={{ display: 'flex', gap: 4 }}>
                  <button onClick={async () => { await fetch(`/api/plugins/${selected.id}/test`, { method: 'POST', headers: authHeaders() }); load() }} style={{ padding: '3px 7px', borderRadius: 4, background: '#122422', color: '#38B889', border: '1px solid #38B889', cursor: 'pointer' }}><CheckCircle2 size={11} /> Test</button>
                  <button onClick={async () => { await fetch(`/api/plugins/${selected.id}/toggle`, { method: 'POST', headers: authHeaders(), body: JSON.stringify({ enabled: !selected.enabled }) }); load() }} style={{ padding: '3px 7px', borderRadius: 4, background: '#C5A46D', color: '#171A1E', border: 'none', fontWeight: 700, cursor: 'pointer' }}>{selected.enabled ? 'Disable' : 'Enable'}</button>
                  <button onClick={async () => { await fetch(`/api/plugins/${selected.id}`, { method: 'DELETE', headers: authHeaders() }); setSelectedId(''); load() }} style={{ padding: '3px 7px', borderRadius: 4, background: 'transparent', color: '#D9534F', border: '1px solid #D9534F', cursor: 'pointer' }}><Trash2 size={11} /></button>
                </div>
              </div>
              <div>{selected.description}</div>
              <div><Layers size={11} /> Tools: {(selected.tools || []).map((t: any) => t.name).join(', ')}</div>
              <div><Shield size={11} /> Permissions: {(selected.permissions || []).join(', ')}</div>
              <div style={{ display: 'flex', gap: 4 }}>
                <KeyRound size={12} color="#C5A46D" />
                <input value={credKey} onChange={(e) => setCredKey(e.target.value)} placeholder="Key" style={{ width: 90, padding: 4, background: '#122422', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.25)', borderRadius: 4 }} />
                <input type="password" value={credVal} onChange={(e) => setCredVal(e.target.value)} placeholder="Secret" style={{ flex: 1, padding: 4, background: '#122422', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.25)', borderRadius: 4 }} />
                <button onClick={async () => { await fetch(`/api/plugins/${selected.id}/credentials`, { method: 'POST', headers: authHeaders(), body: JSON.stringify({ credentials: { [credKey]: credVal } }) }); setCredKey(''); setCredVal(''); load() }} style={{ padding: '4px 8px', background: '#38B889', color: '#171A1E', border: 'none', borderRadius: 4, fontWeight: 700, cursor: 'pointer' }}>Save</button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
