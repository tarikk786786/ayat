import React, { useEffect, useState } from 'react'
import { Blocks, Power, RotateCcw, Search, Wrench } from 'lucide-react'

interface CapabilityCenterProps {
  authHeaders: () => HeadersInit
}

export const CapabilityCenter: React.FC<CapabilityCenterProps> = ({ authHeaders }) => {
  const [data, setData] = useState<any>(null)
  const [q, setQ] = useState('')
  const [note, setNote] = useState('')
  const [tab, setTab] = useState<'registry' | 'logs'>('registry')

  const hdrs = () => ({ ...(authHeaders() as Record<string, string>), 'Content-Type': 'application/json' })

  const load = async () => {
    try {
      const r = await fetch('/api/capabilities/center', { headers: authHeaders() })
      if (r.ok) setData(await r.json())
    } catch {}
  }

  useEffect(() => { load() }, [])

  const discover = async (e?: React.FormEvent) => {
    e?.preventDefault()
    if (!q.trim()) return
    setNote('Searching GitHub repositories...')
    const r = await fetch('/api/capabilities/github-discover', {
      method: 'POST',
      headers: hdrs(),
      body: JSON.stringify({ query: q, limit: 8 }),
    })
    const d = await r.json()
    setNote(d.ok ? `Discovered ${d.items?.length ?? 0} GitHub capabilities.` : `Error: ${d.error}`)
    load()
  }

  const adapt = async (it: any) => {
    const r = await fetch('/api/capabilities/adapt', {
      method: 'POST',
      headers: hdrs(),
      body: JSON.stringify({
        cap_id: it.cap_id,
        name: it.name,
        purpose: it.description || it.name,
        cap_type: it.cap_type,
        repo_full_name: it.repo_full_name,
        license: it.license,
        // Server ignores client approval flags; never claim approval from the browser.
        approved: false,
      }),
    })
    const d = await r.json()
    setNote(
      d.status === 'APPROVAL_REQUIRED'
        ? `Approval required before adapting ${it.name}`
        : (d.ok ? `Adapted ${it.name} (v${d.version})` : d.message || 'Adapt failed'),
    )
    load()
  }

  const toggle = async (it: any) => {
    await fetch('/api/capabilities/toggle', {
      method: 'POST',
      headers: hdrs(),
      body: JSON.stringify({ cap_id: it.cap_id, enabled: !it.enabled }),
    })
    load()
  }

  const rollback = async (it: any) => {
    const r = await fetch('/api/capabilities/rollback', {
      method: 'POST',
      headers: hdrs(),
      body: JSON.stringify({ cap_id: it.cap_id }),
    })
    const d = await r.json()
    setNote(d.ok ? `Rolled back ${it.name} to v${d.version}` : d.error)
    load()
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      <form onSubmit={discover} style={{ display: 'flex', gap: 6 }}>
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Discover GitHub Skills, MCP servers, Python/Node tools..."
          aria-label="Discover GitHub Capabilities"
          style={{ flex: 1, padding: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.35)', borderRadius: 4, fontSize: 12 }}
        />
        <button type="submit" style={{ padding: '6px 10px', background: '#C5A46D', color: '#171A1E', border: 'none', borderRadius: 4, fontWeight: 700, fontSize: 11, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
          <Search size={12} /> Discover
        </button>
      </form>
      {note && <div style={{ fontSize: 11, color: '#38B889' }}>{note}</div>}

      <div style={{ display: 'flex', gap: 6 }}>
        <button onClick={() => setTab('registry')} style={{ fontSize: 11, padding: '4px 8px', borderRadius: 4, border: '1px solid rgba(197,164,109,0.35)', background: tab === 'registry' ? '#C5A46D' : '#171A1E', color: tab === 'registry' ? '#171A1E' : '#F7F2E7', fontWeight: 600, cursor: 'pointer' }}>
          Capabilities ({data?.items?.length ?? 0})
        </button>
        <button onClick={() => setTab('logs')} style={{ fontSize: 11, padding: '4px 8px', borderRadius: 4, border: '1px solid rgba(197,164,109,0.35)', background: tab === 'logs' ? '#C5A46D' : '#171A1E', color: tab === 'logs' ? '#171A1E' : '#F7F2E7', fontWeight: 600, cursor: 'pointer' }}>
          Adaptation Logs
        </button>
      </div>

      {tab === 'registry' && (
        <div style={{ display: 'grid', gap: 6, maxHeight: 240, overflowY: 'auto' }}>
          {(data?.items || []).map((it: any) => (
            <div key={it.cap_id} style={{ padding: 7, background: '#171A1E', borderRadius: 4, fontSize: 11, display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
              <div>
                <div><Blocks size={11} color="#C5A46D" style={{ verticalAlign: 'middle', marginRight: 4 }} /><b>{it.name}</b> · {it.cap_type} · v{it.version} · <span style={{ color: '#38B889' }}>{it.status}</span></div>
                <div style={{ color: '#94A3B8', fontSize: 10 }}>{it.repo_full_name || 'Local'} · {it.license} · {it.description}</div>
              </div>
              <div style={{ display: 'flex', gap: 4 }}>
                <button onClick={() => adapt(it)} style={{ fontSize: 10, padding: '2px 6px', background: '#103B36', color: '#38B889', border: '1px solid #38B889', borderRadius: 4, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 3 }}><Wrench size={10} /> Adapt</button>
                <button onClick={() => toggle(it)} style={{ fontSize: 10, padding: '2px 6px', background: 'transparent', color: '#C5A46D', border: '1px solid #C5A46D', borderRadius: 4, cursor: 'pointer' }}><Power size={10} /></button>
                <button onClick={() => rollback(it)} style={{ fontSize: 10, padding: '2px 6px', background: 'transparent', color: '#94A3B8', border: '1px solid rgba(148,163,184,0.4)', borderRadius: 4, cursor: 'pointer' }}><RotateCcw size={10} /></button>
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === 'logs' && (
        <div style={{ display: 'grid', gap: 4, maxHeight: 240, overflowY: 'auto' }}>
          {(data?.logs || []).map((l: any, i: number) => (
            <div key={i} style={{ padding: 5, background: '#171A1E', borderRadius: 4, fontSize: 10 }}>
              <b>[{l.status}]</b> {l.cap_id} · {l.action} · {l.detail}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
