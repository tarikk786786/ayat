import React, { useEffect, useState } from 'react'
import { Activity, Plug, Power, RotateCcw, Sparkles } from 'lucide-react'

interface PluginCenterProps {
  authHeaders: () => HeadersInit
}

export const PluginCenter: React.FC<PluginCenterProps> = ({ authHeaders }) => {
  const [data, setData] = useState<any>(null)
  const [tab, setTab] = useState<'connectors' | 'builder' | 'tools' | 'logs'>('connectors')
  const [nlPrompt, setNlPrompt] = useState('')
  const [pendingBuild, setPendingBuild] = useState<{ approval_id: string; description: string } | null>(null)
  const [note, setNote] = useState('')

  const hdrs = () => ({ ...(authHeaders() as Record<string, string>), 'Content-Type': 'application/json' })

  const load = async () => {
    try {
      const r = await fetch('/api/connectors/center', { headers: authHeaders() })
      if (r.ok) setData(await r.json())
    } catch {}
  }

  useEffect(() => { load() }, [])

  const prepareConnector = async (e?: React.FormEvent) => {
    e?.preventDefault()
    if (!nlPrompt.trim()) return
    const r = await fetch('/api/connectors/build/prepare', {
      method: 'POST',
      headers: hdrs(),
      body: JSON.stringify({ description: nlPrompt }),
    })
    const d = await r.json()
    if (r.ok && d.approval_id) {
      setPendingBuild({ approval_id: d.approval_id, description: d.description })
      setNote(`Draft queued (${d.approval_id}) — review and approve to build connector.`)
    } else {
      setNote(d.error || d.message || 'Prepare failed')
    }
  }

  const approveConnector = async () => {
    if (!pendingBuild) return
    const r = await fetch(`/api/connectors/build/${encodeURIComponent(pendingBuild.approval_id)}/approve`, {
      method: 'POST',
      headers: hdrs(),
      body: '{}',
    })
    const d = await r.json()
    setPendingBuild(null)
    setNote(d.ok ? `Built ${d.connector_id} (${d.tool_id})` : d.error || d.message || 'Build failed')
    load()
  }

  const toggle = async (c: any) => {
    await fetch('/api/connectors/toggle', {
      method: 'POST',
      headers: hdrs(),
      body: JSON.stringify({ connector_id: c.connector_id, enabled: !c.enabled }),
    })
    load()
  }

  const diagnose = async (c: any) => {
    const r = await fetch('/api/connectors/diagnose', {
      method: 'POST',
      headers: hdrs(),
      body: JSON.stringify({ connector_id: c.connector_id }),
    })
    const d = await r.json()
    setNote(`${c.name}: ${d.health_status}`)
    load()
  }

  const rollback = async (c: any) => {
    const r = await fetch('/api/connectors/rollback', {
      method: 'POST',
      headers: hdrs(),
      body: JSON.stringify({ connector_id: c.connector_id }),
    })
    const d = await r.json()
    setNote(d.ok ? `Rolled back ${c.name} to v${d.version}` : d.error)
    load()
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      {note && <div style={{ fontSize: 11, color: '#38B889' }}>{note}</div>}
      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
        {([
          ['connectors', `Connectors (${data?.connectors?.length ?? 0})`],
          ['builder', 'Build My Own Connector'],
          ['tools', `Dynamic Tools (${data?.tools?.length ?? 0})`],
          ['logs', 'Audit & Logs'],
        ] as const).map(([k, label]) => (
          <button key={k} onClick={() => setTab(k)} style={{ fontSize: 11, padding: '4px 8px', borderRadius: 4, border: '1px solid rgba(197,164,109,0.35)', background: tab === k ? '#C5A46D' : '#171A1E', color: tab === k ? '#171A1E' : '#F7F2E7', fontWeight: 600, cursor: 'pointer' }}>
            {label}
          </button>
        ))}
      </div>

      {tab === 'builder' && (
        <form onSubmit={prepareConnector} style={{ display: 'grid', gap: 8 }}>
          <input
            value={nlPrompt}
            onChange={(e) => setNlPrompt(e.target.value)}
            placeholder='e.g. "Connect my Android phone to AYAT and read notifications & battery"'
            aria-label="Build My Own Connector Prompt"
            style={{ padding: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.35)', borderRadius: 4, fontSize: 12 }}
          />
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
            <button type="submit" style={{ justifySelf: 'start', padding: '6px 12px', background: '#103B36', color: '#38B889', border: '1px solid #38B889', borderRadius: 4, fontWeight: 700, fontSize: 11, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
              <Sparkles size={12} /> Plan Connector
            </button>
            {pendingBuild && (
              <button type="button" onClick={approveConnector} style={{ padding: '6px 12px', background: '#C5A46D', color: '#171A1E', border: 'none', borderRadius: 4, fontWeight: 700, fontSize: 11, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                <Sparkles size={12} /> Approve & Build Connector
              </button>
            )}
          </div>
        </form>
      )}

      {tab === 'connectors' && (
        <div style={{ display: 'grid', gap: 6, maxHeight: 240, overflowY: 'auto' }}>
          {(data?.connectors || []).length === 0 && <div style={{ fontSize: 11, color: '#94A3B8', padding: 8, background: '#171A1E', borderRadius: 4 }}>No custom connectors registered yet. Use Build My Own Connector or /api/connectors/openapi.</div>}
          {(data?.connectors || []).map((c: any) => (
            <div key={c.connector_id} style={{ padding: 7, background: '#171A1E', borderRadius: 4, fontSize: 11, display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
              <div>
                <div><Plug size={11} color="#C5A46D" style={{ verticalAlign: 'middle', marginRight: 4 }} /><b>{c.name}</b> · {c.protocol} · v{c.version} · <span style={{ color: '#38B889' }}>{c.health_status}</span></div>
                <div style={{ color: '#94A3B8', fontSize: 10 }}>{c.category} · {c.endpoint}</div>
              </div>
              <div style={{ display: 'flex', gap: 4 }}>
                <button onClick={() => diagnose(c)} style={{ fontSize: 10, padding: '2px 6px', background: '#103B36', color: '#38B889', border: '1px solid #38B889', borderRadius: 4, cursor: 'pointer' }}><Activity size={10} /></button>
                <button onClick={() => toggle(c)} style={{ fontSize: 10, padding: '2px 6px', background: 'transparent', color: '#C5A46D', border: '1px solid #C5A46D', borderRadius: 4, cursor: 'pointer' }}><Power size={10} /></button>
                <button onClick={() => rollback(c)} style={{ fontSize: 10, padding: '2px 6px', background: 'transparent', color: '#94A3B8', border: '1px solid rgba(148,163,184,0.4)', borderRadius: 4, cursor: 'pointer' }}><RotateCcw size={10} /></button>
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === 'tools' && (
        <div style={{ display: 'grid', gap: 4, maxHeight: 240, overflowY: 'auto' }}>
          {(data?.tools || []).map((t: any) => (
            <div key={t.tool_id} style={{ padding: 5, background: '#171A1E', borderRadius: 4, fontSize: 11 }}>
              <b>{t.tool_id}</b> ({t.required_scope}) — {t.description}
            </div>
          ))}
        </div>
      )}

      {tab === 'logs' && (
        <div style={{ display: 'grid', gap: 4, maxHeight: 240, overflowY: 'auto' }}>
          {(data?.logs || []).map((l: any, i: number) => (
            <div key={i} style={{ padding: 5, background: '#171A1E', borderRadius: 4, fontSize: 10 }}>
              <b>[{l.status}]</b> {l.connector_id} · {l.action} · {l.detail}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
