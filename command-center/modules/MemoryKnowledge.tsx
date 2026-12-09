import React, { useEffect, useState } from 'react'
import { Database, Download, Search, Trash2 } from 'lucide-react'
import { AyatClient } from '../services/ayatClient'

interface Props {
  client: AyatClient
  onError: (msg: string) => void
}

export const MemoryKnowledge: React.FC<Props> = ({ client, onError }) => {
  const [mem, setMem] = useState<Record<string, Record<string, any>>>({})
  const [convs, setConvs] = useState<any[]>([])
  const [q, setQ] = useState('')
  const [cat, setCat] = useState('notes')
  const [key, setKey] = useState('')
  const [val, setVal] = useState('')

  const load = async (query = q) => {
    try {
      const [m, c] = await Promise.all([
        client.get(`/api/memory?q=${encodeURIComponent(query)}`),
        client.get(`/api/conversations?q=${encodeURIComponent(query)}`),
      ])
      setMem(m.memory || {})
      setConvs(c.conversations || [])
    } catch (e: any) {
      onError(e.message)
    }
  }

  useEffect(() => {
    load('')
  }, [])

  const save = async () => {
    if (!key.trim() || !val.trim()) return
    await client.post('/api/memory', { category: cat, key, value: val })
    setKey('')
    setVal('')
    load()
  }

  const exportMemory = async () => {
    const d = await client.get('/api/cc/memory/export')
    const blob = new Blob([JSON.stringify(d.memory, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `ayat-memory-${Date.now()}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div style={{ display: 'grid', gap: 12 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h3 style={{ margin: 0, fontSize: 16, color: 'var(--cc-gold)', display: 'flex', alignItems: 'center', gap: 6 }}>
          <Database size={16} /> Memory &amp; Knowledge Center
        </h3>
        <button onClick={exportMemory} style={btnSec}><Download size={12} /> Export Memory</button>
      </div>

      <div style={{ display: 'flex', gap: 6 }}>
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search personal memory & conversations..." style={{ ...inpStyle, flex: 1 }} />
        <button onClick={() => load(q)} style={btnPri}><Search size={12} /> Search</button>
      </div>

      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
        <select value={cat} onChange={(e) => setCat(e.target.value)} style={inpStyle}>
          {['identity', 'preferences', 'projects', 'relationships', 'wishes', 'notes'].map((c) => <option key={c} value={c}>{c}</option>)}
        </select>
        <input value={key} onChange={(e) => setKey(e.target.value)} placeholder="Key..." style={{ ...inpStyle, width: 130 }} />
        <input value={val} onChange={(e) => setVal(e.target.value)} placeholder="Value..." style={{ ...inpStyle, flex: 1 }} />
        <button onClick={save} style={{ ...btnPri, background: '#38B889' }}>Save Fact</button>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(270px, 1fr))', gap: 10 }}>
        <div style={{ padding: 10, borderRadius: 8, background: 'var(--cc-surface-alt)', border: '1px solid var(--cc-border)', maxHeight: 260, overflowY: 'auto', display: 'grid', gap: 6 }}>
          <b style={{ fontSize: 12, color: 'var(--cc-gold)' }}>Personal Memory (Accessible to KIRA &amp; ORIN)</b>
          {Object.entries(mem).map(([c, entries]) =>
            Object.entries(entries || {}).map(([k, entry]: [string, any]) => (
              <div key={`${c}.${k}`} style={{ padding: 7, borderRadius: 6, background: 'var(--cc-bg)', fontSize: 11, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span><b style={{ color: 'var(--cc-gold)' }}>[{c}] {k}:</b> {entry?.value}</span>
                <button onClick={() => client.del(`/api/memory/${encodeURIComponent(c)}/${encodeURIComponent(k)}`).then(() => load())} style={{ background: 'transparent', border: 'none', color: '#D9534F', cursor: 'pointer' }}><Trash2 size={12} /></button>
              </div>
            ))
          )}
        </div>

        <div style={{ padding: 10, borderRadius: 8, background: 'var(--cc-surface-alt)', border: '1px solid var(--cc-border)', maxHeight: 260, overflowY: 'auto', display: 'grid', gap: 6 }}>
          <b style={{ fontSize: 12, color: 'var(--cc-gold)' }}>Conversation Memory ({convs.length} Sessions)</b>
          {convs.map((cv) => (
            <div key={cv.id} style={{ padding: 7, borderRadius: 6, background: 'var(--cc-bg)', fontSize: 11 }}>
              <b>{cv.title}</b> · <span style={{ color: 'var(--cc-muted)' }}>{cv.language}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

const inpStyle: React.CSSProperties = { padding: '6px 9px', borderRadius: 6, border: '1px solid var(--cc-border)', background: 'var(--cc-bg)', color: 'var(--cc-text)', fontSize: 12 }
const btnPri: React.CSSProperties = { padding: '6px 12px', borderRadius: 6, border: 'none', background: 'var(--cc-gold)', color: '#171A1E', fontWeight: 700, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 5, fontSize: 12 }
const btnSec: React.CSSProperties = { padding: '5px 9px', borderRadius: 6, border: '1px solid var(--cc-border)', background: 'var(--cc-surface-alt)', color: 'var(--cc-text)', cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4, fontSize: 11 }
