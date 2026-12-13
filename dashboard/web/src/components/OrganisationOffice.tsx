import React, { useEffect, useMemo, useState } from 'react'
const useAutoAnimate = <T extends HTMLElement = HTMLDivElement>() => [React.useRef<T | null>(null)] as const
import { Bot, Building2, Check, RefreshCw, Users } from 'lucide-react'
import { SupportOrb } from '../visual/SupportOrb'

interface Props {
  authHeaders: () => HeadersInit
  hasToken: boolean
  onError: (msg: string) => void
}

/** Departments adapted from Mission Control / Agency / CrewSpace patterns — wired to AYAT ORIN agents. */
const DEPTS: { id: string; name: string; agentIds: string[]; brief: string }[] = [
  { id: 'exec', name: 'Executive', agentIds: ['ORIN', 'KIRA'], brief: 'Control plane & companion CEO path' },
  { id: 'ops', name: 'Operations', agentIds: ['VESK', 'DASH'], brief: 'Execution & monitoring' },
  { id: 'research', name: 'Research', agentIds: ['NOVA', 'LUMA'], brief: 'Discovery & knowledge' },
  { id: 'growth', name: 'Growth / Loop', agentIds: ['LOOP'], brief: 'Evolve & continuous improvement' },
]

/**
 * AI Organisation / coworker office — not a single orb.
 * Uses live `/api/agents` + `/api/tasks` with department structure and delegation.
 */
export const OrganisationOffice: React.FC<Props> = ({ authHeaders, hasToken, onError }) => {
  const [agents, setAgents] = useState<any[]>([])
  const [tasks, setTasks] = useState<any[]>([])
  const [selected, setSelected] = useState<string | null>(null)
  const [title, setTitle] = useState('')
  const [agentId, setAgentId] = useState('ORIN')
  const [action, setAction] = useState('plan')
  const [busy, setBusy] = useState(false)
  const [authNote, setAuthNote] = useState('')
  const [events, setEvents] = useState<any[]>([])
  const [activityRef] = useAutoAnimate()
  const [chipRef] = useAutoAnimate()

  const load = async () => {
    if (!hasToken) {
      setAuthNote('Sign in via /login, paste a bearer in Settings, or enable AYAT_DEV_AUTH=1 for localhost preview.')
      setAgents([])
      setTasks([])
      setEvents([])
      return
    }
    setAuthNote('')
    try {
      const [ra, rt, rl] = await Promise.all([
        fetch('/api/agents', { headers: authHeaders() }),
        fetch('/api/tasks', { headers: authHeaders() }),
        fetch('/api/logs?limit=40', { headers: authHeaders() }),
      ])
      if (ra.status === 401) {
        setAuthNote('Unauthorized — authenticate to load coworkers and assignments.')
        return
      }
      if (!ra.ok) throw new Error(`Agents HTTP ${ra.status}`)
      const da = await ra.json()
      setAgents(da.agents || [])
      const dt = rt.ok ? await rt.json() : {}
      setTasks(dt.tasks || da.recent_tasks || [])
      if (rl.ok) {
        const ld = await rl.json()
        const raw = ld.logs || ld.events || []
        const orgish = raw.filter((e: any) => {
          const blob = `${e.component || ''} ${e.topic || ''} ${e.message || ''} ${e.action || ''}`.toUpperCase()
          return /ORIN|AGENT|TASK|OFFICE|APPROVAL|DELEGAT|VESK|KIRA|NOVA|LUMA|DASH|LOOP/.test(blob)
        })
        setEvents(orgish.length ? orgish : raw.slice(0, 12))
      } else {
        setEvents([])
      }
      if (!selected && (da.agents || [])[0]) setSelected(da.agents[0].id)
    } catch (e: any) {
      onError(e.message)
    }
  }

  useEffect(() => {
    load()
  }, [hasToken])

  const byId = useMemo(() => {
    const m = new Map<string, any>()
    agents.forEach((a) => m.set(String(a.id).toUpperCase(), a))
    return m
  }, [agents])

  const selectedAgent = agents.find((a) => a.id === selected) || null
  const agentTasks = tasks.filter((t) => String(t.agent_id).toUpperCase() === String(selected || '').toUpperCase())

  const kanban = useMemo(() => {
    const cols: { id: string; title: string; match: (s: string) => boolean }[] = [
      { id: 'todo', title: 'Queued', match: (s) => !s || s.includes('PEND') || s.includes('QUEUED') || s === 'IDLE' || s.includes('CREATED') },
      { id: 'run', title: 'Working', match: (s) => s.includes('RUN') || s.includes('ACTIVE') || s.includes('PROGRESS') },
      { id: 'wait', title: 'Waiting / Approval', match: (s) => s.includes('WAIT') || s.includes('APPROVAL') || s.includes('BLOCK') },
      { id: 'done', title: 'Done', match: (s) => s.includes('DONE') || s.includes('COMPLETE') || s.includes('OK') || s.includes('SUCCESS') },
    ]
    const buckets: Record<string, any[]> = { todo: [], run: [], wait: [], done: [], other: [] }
    for (const t of tasks) {
      const s = String(t.status || '').toUpperCase()
      const col = cols.find((c) => c.match(s))
      buckets[col ? col.id : 'other'].push(t)
    }
    return { cols, buckets }
  }, [tasks])

  const dispatch = async () => {
    if (!title.trim()) return
    setBusy(true)
    try {
      const r = await fetch('/api/tasks', {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify({ title, agent_id: agentId, action }),
      })
      if (!r.ok) throw new Error(`Task HTTP ${r.status}`)
      setTitle('')
      await load()
    } catch (e: any) {
      onError(e.message)
    } finally {
      setBusy(false)
    }
  }

  const approve = async (id: string) => {
    const r = await fetch(`/api/tasks/${encodeURIComponent(id)}/approve`, {
      method: 'POST',
      headers: authHeaders(),
    })
    if (r.ok) load()
    else onError(`Approve HTTP ${r.status}`)
  }

  return (
    <div className="ayat-office">
      {authNote && (
        <div
          style={{
            marginBottom: 12,
            padding: '10px 12px',
            borderRadius: 8,
            border: '1px solid rgba(217,164,65,0.45)',
            background: 'rgba(217,164,65,0.12)',
            color: '#F7F2E7',
            fontSize: 13,
          }}
        >
          {authNote}
        </div>
      )}
      <div className="ayat-cc-toolbar">
        <div>
          <h2 className="ayat-cc-title">
            <Building2 size={18} style={{ marginRight: 8, verticalAlign: -3 }} />
            AI Organisation Office
          </h2>
          <p className="ayat-cc-sub">
            Departments, coworkers, assignments and approvals — CrewSpace / Atlas / Mission Control patterns on AYAT ORIN agents.
          </p>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <SupportOrb
            state={busy || tasks.some((t) => String(t.status || '').includes('RUNNING')) ? 'executing' : 'idle'}
            level={busy ? 0.4 : 0.08}
            size={52}
            label="Office pulse"
          />
          <button type="button" className="ayat-btn" onClick={load}>
            <RefreshCw size={14} /> Refresh
          </button>
        </div>
      </div>

      <div className="ayat-office-layout">
        <aside className="ayat-card ayat-glass ayat-office-depts">
          <div className="ayat-cc-cell-h">
            <Users size={14} /> Departments
          </div>
          {DEPTS.map((d) => (
            <div key={d.id} className="ayat-office-dept">
              <div className="ayat-cc-row-title">{d.name}</div>
              <div className="ayat-cc-row-meta">{d.brief}</div>
              <div className="ayat-office-chips">
                {d.agentIds.map((id) => {
                  const a = byId.get(id)
                  const present = Boolean(a)
                  return (
                    <button
                      key={id}
                      type="button"
                      className={`ayat-office-chip ${selected === id || selected === a?.id ? 'on' : ''} ${present ? '' : 'missing'}`}
                      onClick={() => present && setSelected(a.id)}
                      disabled={!present}
                      title={present ? a.role : 'Not registered in /api/agents'}
                    >
                      {id}
                    </button>
                  )
                })}
              </div>
            </div>
          ))}
          <div className="ayat-office-dept">
            <div className="ayat-cc-row-title">All registered</div>
            <div className="ayat-office-chips" ref={chipRef}>
              {agents.map((a) => (
                <button
                  key={a.id}
                  type="button"
                  className={`ayat-office-chip ${selected === a.id ? 'on' : ''}`}
                  onClick={() => setSelected(a.id)}
                >
                  {a.id}
                </button>
              ))}
            </div>
            {!agents.length && <p className="ayat-cc-empty">No agents from API.</p>}
          </div>
        </aside>

        <section className="ayat-card ayat-glass">
          <div className="ayat-cc-cell-h">
            <Bot size={14} /> Coworker profile
          </div>
          {!selectedAgent ? (
            <p className="ayat-cc-empty">Select a coworker.</p>
          ) : (
            <div className="ayat-cc-stack">
              <div className="ayat-cc-row-title" style={{ fontSize: 18 }}>
                {selectedAgent.name || selectedAgent.id}
              </div>
              <div className="ayat-cc-row-meta">
                ID {selectedAgent.id} · {selectedAgent.role || selectedAgent.profile || 'specialist'}
              </div>
              <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
                <span
                  style={{
                    fontSize: 11,
                    fontWeight: 700,
                    letterSpacing: '0.06em',
                    padding: '4px 10px',
                    borderRadius: 999,
                    background: 'rgba(197,164,109,0.15)',
                    color:
                      selectedAgent.status === 'working'
                        ? '#38B889'
                        : selectedAgent.status === 'waiting'
                          ? '#D9A441'
                          : selectedAgent.status === 'error' || selectedAgent.status === 'blocked'
                            ? '#D9534F'
                            : '#C7C0B0',
                  }}
                >
                  {String(selectedAgent.status || 'idle').toUpperCase()}
                  {selectedAgent.stale ? ' · STALE' : ''}
                </span>
                {selectedAgent.task_engine_profile && (
                  <span className="ayat-cc-row-meta">profile {selectedAgent.task_engine_profile}</span>
                )}
              </div>
              {selectedAgent.task_name && (
                <div className="ayat-cc-row">
                  <div>
                    <div className="ayat-cc-row-title">Current task</div>
                    <div className="ayat-cc-row-meta">{selectedAgent.task_name}</div>
                  </div>
                </div>
              )}
              {selectedAgent.profile_note && (
                <p style={{ fontSize: 12, color: '#8E9994', margin: 0 }}>{selectedAgent.profile_note}</p>
              )}
              <div className="ayat-cc-cell-h">Relationships</div>
              <div className="ayat-cc-stack">
                {(() => {
                  const sid = String(selectedAgent.id || '').toUpperCase()
                  const home = DEPTS.find((d) => d.agentIds.includes(sid))
                  const peers = (home?.agentIds || []).filter((id) => id !== sid)
                  const reportsTo = sid === 'ORIN' ? [] : sid === 'KIRA' ? ['ORIN'] : ['ORIN']
                  const lines: string[] = []
                  if (home) lines.push(`Department: ${home.name} — ${home.brief}`)
                  reportsTo.forEach((id) => {
                    const boss = byId.get(id)
                    lines.push(`Reports to: ${id}${boss ? ` (${boss.role || boss.name || 'lead'})` : ''}`)
                  })
                  peers.forEach((id) => {
                    const peer = byId.get(id)
                    lines.push(`Collaborates with: ${id}${peer ? ` · ${String(peer.status || 'idle').toUpperCase()}` : ' · offline'}`)
                  })
                  if (!lines.length) lines.push('No department mapping for this agent.')
                  return lines.map((line) => (
                    <div key={line} className="ayat-cc-row-meta">{line}</div>
                  ))
                })()}
              </div>
              <pre className="ayat-cc-pre">{JSON.stringify(selectedAgent, null, 2).slice(0, 1200)}</pre>
              <div className="ayat-cc-cell-h">Assigned / recent tasks</div>
              {!agentTasks.length ? (
                <p className="ayat-cc-empty">No tasks for this agent yet.</p>
              ) : (
                agentTasks.slice(0, 10).map((t) => (
                  <div key={t.id} className="ayat-cc-row">
                    <div>
                      <div className="ayat-cc-row-title">{t.title}</div>
                      <div className="ayat-cc-row-meta">{t.status}</div>
                    </div>
                    {String(t.status || '').includes('APPROVAL') && (
                      <button type="button" className="ayat-btn ayat-btn-active" onClick={() => approve(t.id)}>
                        <Check size={12} /> Approve
                      </button>
                    )}
                  </div>
                ))
              )}
            </div>
          )}
        </section>

        <section className="ayat-card ayat-glass">
          <div className="ayat-cc-cell-h">Delegate task</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            <select
              value={agentId}
              onChange={(e) => setAgentId(e.target.value)}
              style={{ padding: 8, borderRadius: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)' }}
            >
              {agents.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.id} — {a.name || a.role}
                </option>
              ))}
            </select>
            <select
              value={action}
              onChange={(e) => setAction(e.target.value)}
              style={{ padding: 8, borderRadius: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)' }}
            >
              <option value="plan">plan (L0)</option>
              <option value="search">search (L1)</option>
              <option value="write">write (L2)</option>
              <option value="install">install (L3)</option>
            </select>
            <textarea
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Task for this coworker…"
              rows={4}
              style={{ padding: 8, borderRadius: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)', resize: 'vertical' }}
            />
            <button type="button" className="ayat-btn ayat-btn-active" disabled={busy} onClick={dispatch}>
              {busy ? 'Dispatching…' : 'Assign task'}
            </button>
          </div>
          <div className="ayat-cc-cell-h" style={{ marginTop: 16 }}>
            Collaboration / event history
          </div>
          <div className="ayat-cc-stack" style={{ maxHeight: 220, overflow: 'auto' }} ref={activityRef}>
            {tasks.slice(0, 8).map((t) => (
              <div key={`t-${t.id}`} className="ayat-cc-row-meta">
                <b>TASK [{t.agent_id}]</b> {t.title} · {t.status}
              </div>
            ))}
            {events.slice(0, 12).map((e, i) => (
              <div key={`e-${i}`} className="ayat-cc-row-meta">
                <b>{e.component || e.topic || 'EVT'}</b>{' '}
                {e.message || e.detail || e.action || e.status || 'event'}
              </div>
            ))}
            {!tasks.length && !events.length && <p className="ayat-cc-empty">No organisation events yet.</p>}
          </div>
        </section>
      </div>

      <section className="ayat-card ayat-glass" style={{ marginTop: 12 }}>
        <div className="ayat-cc-cell-h">Organisation kanban</div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: 10 }}>
          {kanban.cols.map((col) => (
            <div key={col.id} style={{ background: '#12151A', borderRadius: 8, padding: 8, border: '1px solid rgba(197,164,109,0.18)', minHeight: 120 }}>
              <div style={{ fontSize: 11, color: '#C5A46D', fontWeight: 700, marginBottom: 8 }}>
                {col.title} · {kanban.buckets[col.id].length}
              </div>
              <div style={{ display: 'grid', gap: 6 }}>
                {kanban.buckets[col.id].slice(0, 8).map((t) => (
                  <div key={t.id} style={{ padding: 8, borderRadius: 6, background: '#171A1E', border: '1px solid rgba(197,164,109,0.15)' }}>
                    <div style={{ fontSize: 12, fontWeight: 600 }}>{t.title}</div>
                    <div style={{ fontSize: 10, color: '#8E9994' }}>{t.agent_id} · {t.status}</div>
                    {String(t.status || '').toUpperCase().includes('APPROVAL') && (
                      <button type="button" className="ayat-btn ayat-btn-active" style={{ marginTop: 6 }} onClick={() => approve(t.id)}>
                        <Check size={11} /> Approve
                      </button>
                    )}
                  </div>
                ))}
                {!kanban.buckets[col.id].length && <p className="ayat-cc-empty">Empty</p>}
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  )
}
