import React, { useEffect, useState } from 'react'
import { Layers, Plug, Plus, RotateCcw, Search, Trash2 } from 'lucide-react'
import { AyatClient } from '../services/ayatClient'
import { fetchMcpServers, registerRestConnector } from '../integrations/mcpAndConnectors'

interface Props {
  client: AyatClient
  onError: (msg: string) => void
}

export const PluginSkillControl: React.FC<Props> = ({ client, onError }) => {
  const [skills, setSkills] = useState<any[]>([])
  const [actions, setActions] = useState<string[]>([])
  const [mcpServers, setMcpServers] = useState<any[]>([])
  const [searchQ, setSearchQ] = useState('')
  const [discoverOut, setDiscoverOut] = useState<any>(null)
  const [skillName, setSkillName] = useState('')
  const [skillPurpose, setSkillPurpose] = useState('')
  const [restName, setRestName] = useState('')
  const [restUrl, setRestUrl] = useState('')

  const load = async () => {
    try {
      const [sk, mcp] = await Promise.all([
        client.get('/api/skills'),
        fetchMcpServers(client),
      ])
      setSkills(sk.skills || [])
      setActions(sk.actions || [])
      setMcpServers(mcp)
    } catch (e: any) {
      onError(e.message)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const createSkill = async () => {
    if (!skillName.trim() || !skillPurpose.trim()) return
    await client.post('/api/skills/create', { name: skillName, purpose: skillPurpose })
    setSkillName('')
    setSkillPurpose('')
    load()
  }

  const runDiscover = async () => {
    if (!searchQ.trim()) return
    const d = await client.get(`/api/discover?q=${encodeURIComponent(searchQ)}&remote=true`)
    setDiscoverOut(d)
  }

  const addConnector = async () => {
    if (!restName.trim() || !restUrl.trim()) return
    await registerRestConnector(client, restName, restUrl, ['http_get', 'http_post'])
    setRestName('')
    setRestUrl('')
    load()
  }

  return (
    <div style={{ display: 'grid', gap: 14 }}>
      <h3 style={{ margin: 0, fontSize: 16, color: 'var(--cc-gold)', display: 'flex', alignItems: 'center', gap: 6 }}>
        <Layers size={16} /> Plugin, Skill &amp; Universal Connector Control
      </h3>

      {/* Discovery */}
      <div style={{ display: 'flex', gap: 6 }}>
        <input value={searchQ} onChange={(e) => setSearchQ(e.target.value)} placeholder="Discover GitHub, PyPI, npm, Hugging Face, OpenAPI..." style={{ ...inpStyle, flex: 1 }} />
        <button onClick={runDiscover} style={btnPri}><Search size={12} /> Discover</button>
      </div>
      {discoverOut && (
        <pre style={{ margin: 0, padding: 8, borderRadius: 6, background: 'var(--cc-bg)', fontSize: 11, maxHeight: 150, overflow: 'auto' }}>
          {JSON.stringify(discoverOut, null, 2)}
        </pre>
      )}

      {/* Skill Creator & Registry */}
      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
        <input value={skillName} onChange={(e) => setSkillName(e.target.value)} placeholder="New skill slug..." style={inpStyle} />
        <input value={skillPurpose} onChange={(e) => setSkillPurpose(e.target.value)} placeholder="Skill purpose..." style={{ ...inpStyle, flex: 1 }} />
        <button onClick={createSkill} style={btnPri}><Plus size={12} /> Create Skill</button>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: 10 }}>
        <div style={{ padding: 10, borderRadius: 8, background: 'var(--cc-surface-alt)', border: '1px solid var(--cc-border)', display: 'grid', gap: 6, maxHeight: 240, overflowY: 'auto' }}>
          <b style={{ fontSize: 12, color: 'var(--cc-gold)' }}>Skills ({skills.length}) &amp; Builtin Actions ({actions.length})</b>
          {skills.map((s) => (
            <div key={s.name} style={{ padding: 7, borderRadius: 6, background: 'var(--cc-bg)', fontSize: 11, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <b>{s.name}</b> <span style={{ color: '#38B889' }}>({s.status})</span>
                <div style={{ color: 'var(--cc-muted)' }}>{s.purpose}</div>
              </div>
              <div style={{ display: 'flex', gap: 4 }}>
                <button title="Rollback" onClick={() => client.post(`/api/skills/${encodeURIComponent(s.name)}/rollback`).then(load)} style={iconBtn}><RotateCcw size={11} /></button>
                <button title="Delete" onClick={() => client.del(`/api/skills/${encodeURIComponent(s.name)}`).then(load)} style={{ ...iconBtn, color: '#D9534F' }}><Trash2 size={11} /></button>
              </div>
            </div>
          ))}
        </div>

        {/* MCP & REST Connectors */}
        <div style={{ padding: 10, borderRadius: 8, background: 'var(--cc-surface-alt)', border: '1px solid var(--cc-border)', display: 'grid', gap: 6, maxHeight: 240, overflowY: 'auto' }}>
          <b style={{ fontSize: 12, color: 'var(--cc-gold)' }}><Plug size={12} /> MCP &amp; REST Connectors ({mcpServers.length})</b>
          <div style={{ display: 'flex', gap: 4 }}>
            <input value={restName} onChange={(e) => setRestName(e.target.value)} placeholder="Name..." style={{ ...inpStyle, width: 95 }} />
            <input value={restUrl} onChange={(e) => setRestUrl(e.target.value)} placeholder="REST/MCP URL..." style={{ ...inpStyle, flex: 1 }} />
            <button onClick={addConnector} style={btnPri}>Add</button>
          </div>
          {mcpServers.map((m) => (
            <div key={m.id} style={{ padding: 7, borderRadius: 6, background: 'var(--cc-bg)', fontSize: 11, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span><b>{m.name}</b> ({m.transport})</span>
              <button onClick={() => client.post(`/api/mcp/${encodeURIComponent(m.id)}/toggle`, { enabled: !m.enabled }).then(load)} style={{ padding: '2px 7px', borderRadius: 4, border: 'none', background: m.enabled ? '#38B889' : '#D9534F', color: '#171A1E', fontWeight: 700, cursor: 'pointer', fontSize: 10 }}>
                {m.enabled ? 'ACTIVE' : 'OFF'}
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

const inpStyle: React.CSSProperties = { padding: '6px 9px', borderRadius: 6, border: '1px solid var(--cc-border)', background: 'var(--cc-bg)', color: 'var(--cc-text)', fontSize: 12 }
const btnPri: React.CSSProperties = { padding: '6px 12px', borderRadius: 6, border: 'none', background: 'var(--cc-gold)', color: '#171A1E', fontWeight: 700, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 5, fontSize: 12 }
const iconBtn: React.CSSProperties = { background: 'transparent', border: 'none', color: 'var(--cc-text)', cursor: 'pointer' }
