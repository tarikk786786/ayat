import React, { useEffect, useState } from 'react'
import {
  Activity,
  CheckCircle2,
  KeyRound,
  Layers,
  Plug,
  Plus,
  RefreshCw,
  Search,
  Shield,
  Trash2,
  Wrench,
} from 'lucide-react'
import { AyatClient } from '../services/ayatClient'

type PluginTab =
  | 'discover'
  | 'installed'
  | 'mcp'
  | 'api'
  | 'local'
  | 'builder'
  | 'credentials'
  | 'permissions'
  | 'history'
  | 'diagnostics'
  | 'updates'

type AddFlow =
  | 'mcp_server'
  | 'openapi_spec'
  | 'rest_api'
  | 'github_repo'
  | 'local_plugin'
  | 'oauth_app'
  | 'custom_plugin'
  | 'local_network'

interface Props {
  client: AyatClient
  onError: (msg: string) => void
}

const TABS: { id: PluginTab; label: string }[] = [
  { id: 'discover', label: '1. Discover Plugins' },
  { id: 'installed', label: '2. Installed Plugins' },
  { id: 'mcp', label: '3. MCP Servers' },
  { id: 'api', label: '4. API Integrations' },
  { id: 'local', label: '5. Local Plugins' },
  { id: 'builder', label: '6. Custom Connector Builder' },
  { id: 'credentials', label: '7. Plugin Credentials' },
  { id: 'permissions', label: '8. Permissions' },
  { id: 'history', label: '9. Execution History' },
  { id: 'diagnostics', label: '10. Plugin Diagnostics' },
  { id: 'updates', label: '11. Updates & Versions' },
]

const ADD_FLOWS: { id: AddFlow; label: string; hint: string }[] = [
  { id: 'mcp_server', label: 'Connect MCP Server', hint: 'Model Context Protocol stdio or HTTP server' },
  { id: 'openapi_spec', label: 'Import OpenAPI Specification', hint: 'Parse OpenAPI JSON into dynamic tools' },
  { id: 'rest_api', label: 'Connect REST API', hint: 'Register REST endpoint + auth' },
  { id: 'github_repo', label: 'Import GitHub Repository', hint: 'Connect GitHub repo plugin or skill' },
  { id: 'local_plugin', label: 'Install Local Plugin', hint: 'Register local Python/Node plugin' },
  { id: 'oauth_app', label: 'Connect OAuth Application', hint: 'Configure OAuth client scopes' },
  { id: 'custom_plugin', label: 'Create Custom Plugin', hint: 'Define custom tool & permissions' },
  { id: 'local_network', label: 'Connect Local Network Service', hint: 'LAN service (VEXYL, Ollama, Home Assistant)' },
]

export const PluginCenterModule: React.FC<Props> = ({ client, onError }) => {
  const [tab, setTab] = useState<PluginTab>('installed')
  const [plugins, setPlugins] = useState<any[]>([])
  const [tools, setTools] = useState<any[]>([])
  const [logs, setLogs] = useState<any[]>([])
  const [selectedId, setSelectedId] = useState<string>('')
  const [showAddMenu, setShowAddMenu] = useState(false)
  const [activeFlow, setActiveFlow] = useState<AddFlow | null>(null)

  // Add form state
  const [fName, setFName] = useState('')
  const [fEndpoint, setFEndpoint] = useState('')
  const [fDesc, setFDesc] = useState('')
  const [fSpec, setFSpec] = useState('')
  const [fPerms, setFPerms] = useState('read, network.http')

  // Discovery
  const [discQ, setDiscQ] = useState('')
  const [discOut, setDiscOut] = useState<any>(null)

  // Credentials & Permissions editors
  const [credKey, setCredKey] = useState('')
  const [credVal, setCredVal] = useState('')
  const [permEdit, setPermEdit] = useState('')

  const loadAll = async () => {
    try {
      const [p, l] = await Promise.all([client.get('/api/plugins'), client.get('/api/plugins/logs?limit=60')])
      setPlugins(p.plugins || [])
      setTools(p.tools || [])
      setLogs(l.logs || [])
      if (!selectedId && p.plugins?.length) setSelectedId(p.plugins[0].id)
    } catch (e: any) {
      onError(e.message)
    }
  }

  useEffect(() => {
    loadAll()
  }, [])

  const submitAddPlugin = async () => {
    if (!activeFlow) return
    try {
      await client.post('/api/plugins/install', {
        kind: activeFlow,
        name: fName || `${activeFlow} integration`,
        endpoint: fEndpoint || 'http://127.0.0.1:8080',
        description: fDesc || `Connected via ${activeFlow}`,
        permissions: fPerms.split(',').map((s) => s.trim()).filter(Boolean),
        spec_json: activeFlow === 'openapi_spec' ? fSpec : undefined,
      })
      setActiveFlow(null)
      setShowAddMenu(false)
      setFName('')
      setFEndpoint('')
      setFDesc('')
      setFSpec('')
      setTab('installed')
      await loadAll()
    } catch (e: any) {
      onError(e.message)
    }
  }

  const selected = plugins.find((p) => p.id === selectedId) || plugins[0] || null

  const filteredPlugins = plugins.filter((p) => {
    if (tab === 'mcp') return p.kind === 'mcp_server'
    if (tab === 'api') return p.kind === 'rest_api' || p.kind === 'openapi_spec' || p.kind === 'oauth_app'
    if (tab === 'local') return p.kind === 'local_plugin' || p.kind === 'local_network'
    return true
  })

  return (
    <div style={{ display: 'grid', gap: 12 }}>
      {/* Header + Prominent Add Plugin Button */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10 }}>
        <div>
          <h2 style={{ margin: 0, fontSize: 18, color: 'var(--cc-gold)', display: 'flex', alignItems: 'center', gap: 8 }}>
            <Plug size={18} /> PLUGINS &amp; INTEGRATIONS CENTER
          </h2>
          <div style={{ fontSize: 12, color: 'var(--cc-muted)' }}>
            {plugins.length} Installed Plugins · {tools.length} Shared Dynamic Tools Registered
          </div>
        </div>
        <div style={{ display: 'flex', gap: 8 }}>
          <button onClick={loadAll} style={btnSec}><RefreshCw size={13} /> Refresh</button>
          <button
            onClick={() => {
              setShowAddMenu((v) => !v)
              setActiveFlow(null)
            }}
            style={{ ...btnPri, padding: '8px 16px', fontSize: 13 }}
          >
            <Plus size={15} /> Add Plugin
          </button>
        </div>
      </div>

      {/* Add Plugin 8-Flow Selector */}
      {showAddMenu && (
        <div style={{ padding: 14, borderRadius: 10, background: 'var(--cc-surface-alt)', border: '1px solid var(--cc-gold)', display: 'grid', gap: 10 }}>
          <div style={{ fontWeight: 700, fontSize: 13, color: 'var(--cc-gold)' }}>Select Integration Method</div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(195px, 1fr))', gap: 8 }}>
            {ADD_FLOWS.map((fl) => (
              <button
                key={fl.id}
                onClick={() => setActiveFlow(fl.id)}
                style={{
                  textAlign: 'left',
                  padding: 9,
                  borderRadius: 8,
                  border: `1px solid ${activeFlow === fl.id ? 'var(--cc-gold)' : 'var(--cc-border)'}`,
                  background: activeFlow === fl.id ? 'var(--cc-emerald)' : 'var(--cc-bg)',
                  color: 'var(--cc-text)',
                  cursor: 'pointer',
                }}
              >
                <div style={{ fontSize: 12, fontWeight: 700 }}>{fl.label}</div>
                <div style={{ fontSize: 10, color: 'var(--cc-muted)' }}>{fl.hint}</div>
              </button>
            ))}
          </div>

          {activeFlow && (
            <div style={{ display: 'grid', gap: 8, paddingTop: 8, borderTop: '1px solid var(--cc-border)' }}>
              <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                <input value={fName} onChange={(e) => setFName(e.target.value)} placeholder="Plugin / Service Name..." style={{ ...inpStyle, flex: 1 }} />
                <input value={fEndpoint} onChange={(e) => setFEndpoint(e.target.value)} placeholder="Endpoint URL / Repo / Local Path..." style={{ ...inpStyle, flex: 1 }} />
              </div>
              <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                <input value={fDesc} onChange={(e) => setFDesc(e.target.value)} placeholder="Description..." style={{ ...inpStyle, flex: 1 }} />
                <input value={fPerms} onChange={(e) => setFPerms(e.target.value)} placeholder="Permission scopes (comma-separated)..." style={{ ...inpStyle, flex: 1 }} />
              </div>
              {activeFlow === 'openapi_spec' && (
                <textarea value={fSpec} onChange={(e) => setFSpec(e.target.value)} rows={4} placeholder='Paste OpenAPI JSON (e.g. {"openapi":"3.0.0","info":{"title":"WeatherAPI"},"paths":{"/forecast":{"get":{"summary":"Get forecast"}}}})' style={{ ...inpStyle, fontFamily: 'monospace' }} />
              )}
              <div style={{ display: 'flex', gap: 8 }}>
                <button onClick={submitAddPlugin} style={btnPri}>Install &amp; Register Tools</button>
                <button onClick={() => setActiveFlow(null)} style={btnSec}>Cancel</button>
              </div>
            </div>
          )}
        </div>
      )}

      {/* 11 Plugin Center Pages */}
      <div style={{ display: 'flex', gap: 5, flexWrap: 'wrap' }}>
        {TABS.map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            style={{
              padding: '5px 10px',
              borderRadius: 6,
              border: '1px solid var(--cc-border)',
              background: tab === t.id ? 'var(--cc-gold)' : 'var(--cc-surface-alt)',
              color: tab === t.id ? '#171A1E' : 'var(--cc-text)',
              fontSize: 11,
              fontWeight: 600,
              cursor: 'pointer',
            }}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* Tab Views */}
      {tab === 'discover' && (
        <div style={{ display: 'grid', gap: 10 }}>
          <div style={{ display: 'flex', gap: 8 }}>
            <input value={discQ} onChange={(e) => setDiscQ(e.target.value)} placeholder="Search GitHub, PyPI, npm, Hugging Face plugins..." style={{ ...inpStyle, flex: 1 }} />
            <button onClick={async () => setDiscOut(await client.get(`/api/discover?q=${encodeURIComponent(discQ)}&remote=true`))} style={btnPri}><Search size={13} /> Search</button>
          </div>
          {discOut && <pre style={{ margin: 0, padding: 10, borderRadius: 8, background: 'var(--cc-bg)', fontSize: 11, maxHeight: 240, overflow: 'auto' }}>{JSON.stringify(discOut, null, 2)}</pre>}
        </div>
      )}

      {tab === 'builder' && (
        <div style={{ padding: 12, borderRadius: 8, background: 'var(--cc-surface-alt)', border: '1px solid var(--cc-border)', display: 'grid', gap: 8 }}>
          <b style={{ color: 'var(--cc-gold)', fontSize: 13 }}><Wrench size={13} /> Custom Connector Builder</b>
          <div style={{ fontSize: 12, color: 'var(--cc-muted)' }}>Create a custom REST, MCP, or local script connector and register its tools directly in AYAT&apos;s shared tool registry.</div>
          <button onClick={() => { setShowAddMenu(true); setActiveFlow('custom_plugin') }} style={{ ...btnPri, justifySelf: 'start' }}>Launch Custom Connector Flow</button>
        </div>
      )}

      {tab === 'history' && (
        <div style={{ display: 'grid', gap: 6, maxHeight: 320, overflowY: 'auto' }}>
          {logs.map((l) => (
            <div key={l.id} style={{ padding: 8, borderRadius: 6, background: 'var(--cc-surface-alt)', fontSize: 11, display: 'flex', justifyContent: 'space-between' }}>
              <span><b>[{l.action}]</b> {l.plugin_id} · {l.status} · {l.detail}</span>
              <span style={{ color: 'var(--cc-muted)' }}>{l.ts}</span>
            </div>
          ))}
        </div>
      )}

      {tab === 'diagnostics' && (
        <div style={{ padding: 12, borderRadius: 8, background: 'var(--cc-surface-alt)', border: '1px solid var(--cc-border)', fontSize: 12, display: 'grid', gap: 6 }}>
          <b style={{ color: 'var(--cc-gold)' }}><Activity size={13} /> Shared Dynamic Tool Registry ({tools.length} Active Tools)</b>
          {tools.map((t) => (
            <div key={t.name} style={{ padding: 6, borderRadius: 6, background: 'var(--cc-bg)', display: 'flex', justifyContent: 'space-between' }}>
              <span><b>{t.name}</b> — {t.description}</span>
              <span style={{ color: '#38B889' }}>{t.status} · {t.permission}</span>
            </div>
          ))}
        </div>
      )}

      {(tab === 'installed' || tab === 'mcp' || tab === 'api' || tab === 'local' || tab === 'credentials' || tab === 'permissions' || tab === 'updates') && (
        <div style={{ display: 'grid', gridTemplateColumns: '280px 1fr', gap: 12 }}>
          {/* Plugin List */}
          <div style={{ display: 'grid', gap: 6, alignContent: 'start' }}>
            {filteredPlugins.map((p) => (
              <button
                key={p.id}
                onClick={() => setSelectedId(p.id)}
                style={{
                  textAlign: 'left',
                  padding: 10,
                  borderRadius: 8,
                  border: `1px solid ${selected?.id === p.id ? 'var(--cc-gold)' : 'var(--cc-border)'}`,
                  background: selected?.id === p.id ? 'var(--cc-emerald)' : 'var(--cc-surface-alt)',
                  color: 'var(--cc-text)',
                  cursor: 'pointer',
                }}
              >
                <div style={{ fontWeight: 700, fontSize: 12 }}>{p.name}</div>
                <div style={{ fontSize: 10, color: p.enabled ? '#38B889' : '#D9534F' }}>
                  {p.kind} · v{p.version} · {p.enabled ? p.connection_status : 'DISABLED'}
                </div>
              </button>
            ))}
          </div>

          {/* Plugin Detail Screen */}
          {selected && (
            <div style={{ padding: 14, borderRadius: 10, background: 'var(--cc-surface-alt)', border: '1px solid var(--cc-border)', display: 'grid', gap: 10, alignContent: 'start' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 8 }}>
                <div>
                  <h3 style={{ margin: 0, fontSize: 15, color: 'var(--cc-gold)' }}>{selected.name}</h3>
                  <div style={{ fontSize: 11, color: 'var(--cc-muted)' }}>Provider: {selected.provider} · Version: v{selected.version} · Status: {selected.install_status} / {selected.connection_status}</div>
                </div>
                <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                  <button onClick={async () => { await client.post(`/api/plugins/${selected.id}/test`); loadAll() }} style={btnSec}><CheckCircle2 size={12} /> Test Connection</button>
                  <button onClick={async () => { await client.post(`/api/plugins/${selected.id}/toggle`, { enabled: !selected.enabled }); loadAll() }} style={btnPri}>{selected.enabled ? 'Disable' : 'Enable'}</button>
                  <button onClick={async () => { await client.del(`/api/plugins/${selected.id}`); setSelectedId(''); loadAll() }} style={{ ...btnSec, color: '#D9534F' }}><Trash2 size={12} /> Uninstall</button>
                </div>
              </div>

              <div style={{ fontSize: 12 }}>{selected.description}</div>
              <div style={{ fontSize: 11, color: 'var(--cc-muted)' }}>Endpoint: <code>{selected.endpoint || 'local'}</code></div>

              <div>
                <b style={{ fontSize: 12, color: 'var(--cc-gold)' }}><Layers size={12} /> Registered Tools ({(selected.tools || []).length})</b>
                <div style={{ display: 'grid', gap: 4, marginTop: 4 }}>
                  {(selected.tools || []).map((t: any) => (
                    <div key={t.name} style={{ padding: 6, borderRadius: 6, background: 'var(--cc-bg)', fontSize: 11 }}>
                      <b>{t.name}</b> — {t.description} <span style={{ color: '#38B889' }}>({t.permission})</span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Credentials */}
              <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', alignItems: 'center' }}>
                <KeyRound size={13} color="var(--cc-gold)" />
                <input value={credKey} onChange={(e) => setCredKey(e.target.value)} placeholder="Credential Key (e.g. API_KEY)" style={{ ...inpStyle, width: 170 }} />
                <input type="password" value={credVal} onChange={(e) => setCredVal(e.target.value)} placeholder="Secret Value" style={{ ...inpStyle, flex: 1 }} />
                <button onClick={async () => { await client.post(`/api/plugins/${selected.id}/credentials`, { credentials: { [credKey]: credVal } }); setCredKey(''); setCredVal(''); loadAll() }} style={btnSec}>Save Credential</button>
              </div>

              {/* Permissions */}
              <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', alignItems: 'center' }}>
                <Shield size={13} color="var(--cc-gold)" />
                <input value={permEdit || (selected.permissions || []).join(', ')} onChange={(e) => setPermEdit(e.target.value)} style={{ ...inpStyle, flex: 1 }} />
                <button onClick={async () => { await client.post(`/api/plugins/${selected.id}/permissions`, { permissions: (permEdit || '').split(',').map((s) => s.trim()).filter(Boolean) }); loadAll() }} style={btnSec}>Update Scopes</button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

const inpStyle: React.CSSProperties = { padding: '6px 9px', borderRadius: 6, border: '1px solid var(--cc-border)', background: 'var(--cc-bg)', color: 'var(--cc-text)', fontSize: 12 }
const btnPri: React.CSSProperties = { padding: '6px 12px', borderRadius: 6, border: 'none', background: 'var(--cc-gold)', color: '#171A1E', fontWeight: 700, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 5, fontSize: 12 }
const btnSec: React.CSSProperties = { padding: '5px 9px', borderRadius: 6, border: '1px solid var(--cc-border)', background: 'var(--cc-surface-alt)', color: 'var(--cc-text)', cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4, fontSize: 11 }
