import React, { useEffect, useState } from 'react'
import { Activity, Download, Pause, Play, RefreshCw } from 'lucide-react'
import { AyatClient } from '../services/ayatClient'

interface Props {
  client: AyatClient
  onError: (msg: string) => void
}

export const ObservabilityCenter: React.FC<Props> = ({ client, onError }) => {
  const [events, setEvents] = useState<any[]>([])
  const [severity, setSeverity] = useState('')
  const [search, setSearch] = useState('')
  const [streaming, setStreaming] = useState(true)

  const load = async () => {
    try {
      const d = await client.get(`/api/logs?limit=80&severity=${encodeURIComponent(severity)}`)
      setEvents(d.events || [])
    } catch (e: any) {
      onError(e.message)
    }
  }

  useEffect(() => {
    load()
    if (!streaming) return
    const t = setInterval(load, 4000)
    return () => clearInterval(t)
  }, [severity, streaming])

  const exportJson = () => {
    const blob = new Blob([JSON.stringify(events, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `ayat-observability-${Date.now()}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  const filtered = events.filter(
    (e) =>
      !search ||
      `${e.source} ${e.component} ${e.detail} ${e.status}`.toLowerCase().includes(search.toLowerCase())
  )

  return (
    <div style={{ display: 'grid', gap: 10 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 8 }}>
        <h3 style={{ margin: 0, fontSize: 16, color: 'var(--cc-gold)', display: 'flex', alignItems: 'center', gap: 6 }}>
          <Activity size={16} /> Live Observability Center
        </h3>
        <div style={{ display: 'flex', gap: 6 }}>
          <button onClick={() => setStreaming((s) => !s)} style={btnSec}>{streaming ? <Pause size={12} /> : <Play size={12} />} {streaming ? 'Pause' : 'Resume'}</button>
          <button onClick={load} style={btnSec}><RefreshCw size={12} /> Refresh</button>
          <button onClick={exportJson} style={btnSec}><Download size={12} /> Export</button>
        </div>
      </div>

      <div style={{ display: 'flex', gap: 6 }}>
        <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search events, API, agent, voice..." style={{ flex: 1, padding: 6, borderRadius: 6, border: '1px solid var(--cc-border)', background: 'var(--cc-bg)', color: 'var(--cc-text)', fontSize: 12 }} />
        <select value={severity} onChange={(e) => setSeverity(e.target.value)} style={{ padding: 6, borderRadius: 6, border: '1px solid var(--cc-border)', background: 'var(--cc-bg)', color: 'var(--cc-text)', fontSize: 12 }}>
          <option value="">ALL SEVERITIES</option>
          <option value="INFO">INFO</option>
          <option value="WARN">WARN</option>
          <option value="ERROR">ERROR</option>
        </select>
      </div>

      <div style={{ display: 'grid', gap: 4, maxHeight: 380, overflowY: 'auto' }}>
        {filtered.map((ev) => (
          <div key={ev.id} style={{ padding: 8, borderRadius: 6, background: 'var(--cc-surface-alt)', borderLeft: `3px solid ${ev.severity === 'ERROR' ? '#D9534F' : ev.severity === 'WARN' ? '#D9A441' : '#38B889'}`, fontSize: 11, display: 'flex', justifyContent: 'space-between', gap: 8 }}>
            <span><b>[{ev.severity}] {ev.source}/{ev.component}</b> · {ev.status} · {ev.detail}</span>
            <span style={{ color: 'var(--cc-muted)', whiteSpace: 'nowrap' }}>{ev.ts}</span>
          </div>
        ))}
      </div>
    </div>
  )
}

const btnSec: React.CSSProperties = { padding: '5px 9px', borderRadius: 6, border: '1px solid var(--cc-border)', background: 'var(--cc-surface-alt)', color: 'var(--cc-text)', cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4, fontSize: 11 }
