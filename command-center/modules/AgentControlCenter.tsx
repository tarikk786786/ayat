import React, { useEffect, useState } from 'react'
import { Bot, Check, Play, RefreshCw, RotateCcw } from 'lucide-react'
import { AyatClient } from '../services/ayatClient'

interface Props {
  client: AyatClient
  onError: (msg: string) => void
}

export const AgentControlCenter: React.FC<Props> = ({ client, onError }) => {
  const [agents, setAgents] = useState<any[]>([])
  const [tasks, setTasks] = useState<any[]>([])
  const [statusFilter, setStatusFilter] = useState('ALL')
  const [title, setTitle] = useState('')
  const [agentId, setAgentId] = useState('ORIN')
  const [action, setAction] = useState('plan')

  const load = async () => {
    try {
      const d = await client.get('/api/agents')
      setAgents(d.agents || [])
      setTasks(d.recent_tasks || [])
    } catch (e: any) {
      onError(e.message)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const dispatch = async () => {
    if (!title.trim()) return
    await client.post('/api/tasks', { title, agent_id: agentId, action })
    setTitle('')
    load()
  }

  const approve = async (id: string) => {
    await client.post(`/api/tasks/${encodeURIComponent(id)}/approve`)
    load()
  }

  const retry = async (t: any) => {
    await client.post('/api/tasks', { title: t.title, agent_id: t.agent_id, action: 'plan' })
    load()
  }

  const visibleTasks = tasks.filter((t) => statusFilter === 'ALL' || t.status === statusFilter)

  return (
    <div style={{ display: 'grid', gap: 12 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h3 style={{ margin: 0, fontSize: 16, color: 'var(--cc-gold)', display: 'flex', alignItems: 'center', gap: 6 }}>
          <Bot size={16} /> AI Agent Control Center ({agents.length} Registered)
        </h3>
        <button onClick={load} style={btnSec}><RefreshCw size={12} /> Refresh</button>
      </div>

      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
        <select value={agentId} onChange={(e) => setAgentId(e.target.value)} style={inpStyle}>
          {agents.map((a) => <option key={a.id} value={a.id}>{a.id}</option>)}
        </select>
        <select value={action} onChange={(e) => setAction(e.target.value)} style={inpStyle}>
          <option value="plan">plan (L0)</option>
          <option value="search">search (L1)</option>
          <option value="write">write (L2)</option>
          <option value="install">install (L3 Sensitive)</option>
        </select>
        <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Assign task to agent..." style={{ ...inpStyle, flex: 1 }} />
        <button onClick={dispatch} style={btnPri}><Play size={12} /> Dispatch</button>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(210px, 1fr))', gap: 8 }}>
        {agents.map((a) => (
          <div key={a.id} style={{ padding: 10, borderRadius: 8, background: 'var(--cc-surface-alt)', border: '1px solid var(--cc-border)', fontSize: 11 }}>
            <div style={{ fontWeight: 700, color: 'var(--cc-gold)' }}>{a.name}</div>
            <div style={{ color: 'var(--cc-muted)', marginTop: 2 }}>{a.role}</div>
            <div style={{ color: '#38B889', marginTop: 4 }}>Max Autonomy: Level {a.max_autonomy_level}</div>
          </div>
        ))}
      </div>

      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
        {['ALL', 'QUEUED', 'WAITING_APPROVAL', 'APPROVED'].map((st) => (
          <button key={st} onClick={() => setStatusFilter(st)} style={{ ...btnSec, background: statusFilter === st ? 'var(--cc-gold)' : 'var(--cc-surface-alt)', color: statusFilter === st ? '#171A1E' : 'var(--cc-text)' }}>
            {st}
          </button>
        ))}
      </div>

      <div style={{ display: 'grid', gap: 6, maxHeight: 230, overflowY: 'auto' }}>
        {visibleTasks.map((t) => (
          <div key={t.id} style={{ padding: 9, borderRadius: 8, background: 'var(--cc-surface-alt)', border: '1px solid var(--cc-border)', fontSize: 12, display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
            <div>
              <b>[{t.agent_id}]</b> {t.title} · <span style={{ color: t.status === 'WAITING_APPROVAL' ? '#D9A441' : '#38B889', fontWeight: 700 }}>{t.status}</span>
            </div>
            <div style={{ display: 'flex', gap: 6 }}>
              {t.status === 'WAITING_APPROVAL' && (
                <button onClick={() => approve(t.id)} style={{ padding: '3px 8px', borderRadius: 4, border: 'none', background: '#38B889', color: '#171A1E', fontWeight: 700, cursor: 'pointer' }}><Check size={11} /> Approve</button>
              )}
              <button onClick={() => retry(t)} title="Retry" style={btnSec}><RotateCcw size={11} /></button>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

const inpStyle: React.CSSProperties = { padding: '6px 9px', borderRadius: 6, border: '1px solid var(--cc-border)', background: 'var(--cc-bg)', color: 'var(--cc-text)', fontSize: 12 }
const btnPri: React.CSSProperties = { padding: '6px 12px', borderRadius: 6, border: 'none', background: 'var(--cc-gold)', color: '#171A1E', fontWeight: 700, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 5, fontSize: 12 }
const btnSec: React.CSSProperties = { padding: '5px 9px', borderRadius: 6, border: '1px solid var(--cc-border)', background: 'var(--cc-surface-alt)', color: 'var(--cc-text)', cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4, fontSize: 11 }
