import React, { useEffect, useState } from 'react'
import { Play, RefreshCw, ShieldCheck, XCircle } from 'lucide-react'

interface Props {
  authHeaders: () => HeadersInit
  onError: (msg: string) => void
}

export const EvolvePanel: React.FC<Props> = ({ authHeaders, onError }) => {
  const [status, setStatus] = useState<any>(null)
  const [candidates, setCandidates] = useState<any[]>([])
  const [filter, setFilter] = useState('')
  const [running, setRunning] = useState(false)
  const [lastRun, setLastRun] = useState<any>(null)

  const load = async () => {
    try {
      const s = await fetch('/api/evolve/status', { headers: authHeaders() })
      if (!s.ok) throw new Error(`Evolve status HTTP ${s.status}`)
      setStatus(await s.json())
      const q = filter ? `?status=${encodeURIComponent(filter)}&limit=40` : '?limit=40'
      const c = await fetch(`/api/evolve/candidates${q}`, { headers: authHeaders() })
      if (c.ok) {
        const d = await c.json()
        setCandidates(d.candidates || [])
      }
    } catch (e: any) {
      onError(e.message)
    }
  }

  useEffect(() => {
    load()
  }, [filter])

  const runCycle = async () => {
    setRunning(true)
    onError('')
    try {
      const r = await fetch('/api/evolve/run', {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify({ include_remote: true }),
      })
      if (!r.ok) throw new Error(`Evolve run HTTP ${r.status}`)
      const d = await r.json()
      setLastRun(d)
      await load()
    } catch (e: any) {
      onError(e.message)
    } finally {
      setRunning(false)
    }
  }

  const decide = async (id: string, approve: boolean) => {
    try {
      const r = await fetch(`/api/evolve/candidates/${encodeURIComponent(id)}/decide`, {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify({ approve, note: approve ? 'Queued for future sandbox' : 'Rejected in review' }),
      })
      if (!r.ok) throw new Error(`Decide HTTP ${r.status}`)
      await load()
    } catch (e: any) {
      onError(e.message)
    }
  }

  return (
    <div style={{ display: 'grid', gap: 12 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
        <div>
          <h2 style={{ margin: 0, color: '#C5A46D', fontSize: 16 }}>AYAT Evolve</h2>
          <div style={{ fontSize: 11, color: '#8E9994', marginTop: 4 }}>
            Autonomous intelligence — Discover · Research · Evaluate · Verify. Phase {status?.phase ?? 1} · Autonomy Level {status?.autonomy_level ?? 1} (recommend only).
          </div>
        </div>
        <div style={{ display: 'flex', gap: 8 }}>
          <button onClick={load} style={{ padding: '6px 10px', borderRadius: 6, background: '#171A1E', color: '#C5A46D', border: '1px solid rgba(197,164,109,0.3)', cursor: 'pointer', fontSize: 11 }}>
            <RefreshCw size={12} /> Refresh
          </button>
          <button onClick={runCycle} disabled={running} style={{ padding: '6px 12px', borderRadius: 6, background: '#C5A46D', color: '#171A1E', border: 'none', fontWeight: 700, cursor: 'pointer', fontSize: 12, display: 'inline-flex', alignItems: 'center', gap: 6 }}>
            <Play size={13} /> {running ? 'Running…' : 'Run Level-1 Cycle'}
          </button>
        </div>
      </div>

      {status?.candidates && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(120px, 1fr))', gap: 8, fontSize: 11 }}>
          {Object.entries(status.candidates).map(([k, v]) => (
            <div key={k} style={{ padding: 8, borderRadius: 6, background: '#171A1E' }}>
              <div style={{ color: '#8E9994' }}>{k}</div>
              <div style={{ color: '#C5A46D', fontWeight: 700, fontSize: 16 }}>{String(v)}</div>
            </div>
          ))}
        </div>
      )}

      {lastRun?.summary && (
        <div style={{ fontSize: 11, padding: 8, borderRadius: 6, background: '#171A1E', border: '1px solid rgba(56,184,137,0.3)' }}>
          Last cycle: discovered {lastRun.summary.discovered} · shortlisted {lastRun.summary.shortlisted} · rejected {lastRun.summary.rejected}
          <div style={{ color: '#8E9994', marginTop: 4 }}>{lastRun.summary.note}</div>
        </div>
      )}

      {status?.coverage && (
        <div style={{ fontSize: 11, padding: 8, borderRadius: 6, background: '#171A1E' }}>
          <b style={{ color: '#C5A46D' }}>Source coverage</b>
          <div style={{ marginTop: 4, color: '#C7C0B0' }}>Available: {(status.coverage.available_without_extra_keys || []).join(' · ')}</div>
          <div style={{ marginTop: 4, color: '#D9A441' }}>Needs keys: {(status.coverage.needs_keys_or_permission || []).join(' · ')}</div>
        </div>
      )}

      <div style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
        <span style={{ fontSize: 11, color: '#8E9994' }}>Filter</span>
        <select value={filter} onChange={(e) => setFilter(e.target.value)} style={{ padding: 6, borderRadius: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)', fontSize: 11 }}>
          <option value="">All</option>
          <option value="shortlisted">Shortlisted</option>
          <option value="researching">Researching</option>
          <option value="rejected">Rejected</option>
          <option value="approved_for_sandbox">Approved for sandbox</option>
        </select>
      </div>

      <div style={{ display: 'grid', gap: 8, maxHeight: 360, overflowY: 'auto' }}>
        {candidates.length === 0 && <div style={{ fontSize: 12, color: '#8E9994' }}>No candidates yet — run a Level-1 cycle.</div>}
        {candidates.map((c) => (
          <div key={c.id} style={{ padding: 10, borderRadius: 6, background: '#171A1E', border: '1px solid rgba(197,164,109,0.2)', display: 'grid', gap: 4 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8, flexWrap: 'wrap' }}>
              <div>
                <b style={{ color: '#F7F2E7', fontSize: 13 }}>{c.name}</b>
                <span style={{ color: '#38B889', fontSize: 11 }}> · {c.status} · score {c.score_total}</span>
              </div>
              <div style={{ fontSize: 11, color: '#8E9994' }}>{c.source} · {c.category}</div>
            </div>
            <div style={{ fontSize: 11, color: '#C7C0B0' }}>{c.description}</div>
            <div style={{ fontSize: 11, color: '#8E9994' }}>{c.why_ayat}</div>
            {c.url && (
              <a href={c.url} target="_blank" rel="noreferrer" style={{ color: '#C5A46D', fontSize: 11 }}>
                {c.url}
              </a>
            )}
            <div style={{ display: 'flex', gap: 6 }}>
              <button onClick={() => decide(c.id, true)} style={{ padding: '4px 8px', borderRadius: 4, border: 'none', background: '#38B889', color: '#171A1E', fontWeight: 700, cursor: 'pointer', fontSize: 11, display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                <ShieldCheck size={12} /> Approve sandbox
              </button>
              <button onClick={() => decide(c.id, false)} style={{ padding: '4px 8px', borderRadius: 4, border: '1px solid #D9534F', background: '#171A1E', color: '#D9534F', fontWeight: 700, cursor: 'pointer', fontSize: 11, display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                <XCircle size={12} /> Reject
              </button>
            </div>
          </div>
        ))}
      </div>

      {Array.isArray(status?.capability_map) && status.capability_map.length > 0 && (
        <div style={{ fontSize: 11 }}>
          <b style={{ color: '#C5A46D' }}>Known AYAT modules</b>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 6, marginTop: 6 }}>
            {status.capability_map.slice(0, 16).map((m: any) => (
              <div key={m.key} style={{ padding: 6, borderRadius: 6, background: '#171A1E' }}>
                <div style={{ color: '#F7F2E7' }}>{m.key} <span style={{ color: m.status === 'present' ? '#38B889' : '#D9A441' }}>({m.status})</span></div>
                <div style={{ color: '#8E9994' }}>{m.module_path}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
