import React, { useEffect, useState } from 'react'
import { Bot, Check, Play, Send, Sparkles, XCircle } from 'lucide-react'
import { AyatClient } from '../services/ayatClient'

interface Props {
  client: AyatClient
  initialPrompt?: string
  onError: (msg: string) => void
}

export const AiCommandWindow: React.FC<Props> = ({ client, initialPrompt = '', onError }) => {
  const [messages, setMessages] = useState<any[]>([])
  const [input, setInput] = useState(initialPrompt)
  const [tasks, setTasks] = useState<any[]>([])
  const [busy, setBusy] = useState(false)
  const [lastTrace, setLastTrace] = useState<any>(null)

  const load = async () => {
    try {
      const [c, t] = await Promise.all([
        client.get('/api/conversations/command_center'),
        client.get('/api/tasks?limit=12'),
      ])
      setMessages(c.messages || [])
      setTasks(t.tasks || [])
    } catch {}
  }

  useEffect(() => {
    load()
  }, [])

  useEffect(() => {
    if (initialPrompt) setInput(initialPrompt)
  }, [initialPrompt])

  const sendCommand = async () => {
    const txt = input.trim()
    if (!txt || busy) return
    setInput('')
    setBusy(true)
    onError('')
    try {
      const res = await client.post('/api/chat', { message: txt, conversation_id: 'command_center' })
      setLastTrace(res)
      await load()
    } catch (e: any) {
      onError(e.message)
    } finally {
      setBusy(false)
    }
  }

  const approveTask = async (id: string) => {
    await client.post(`/api/tasks/${encodeURIComponent(id)}/approve`)
    load()
  }

  const dispatchAgentTask = async (title: string, agentId: string, action: string) => {
    await client.post('/api/tasks', { title, agent_id: agentId, action })
    load()
  }

  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: 14 }}>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
        <h3 style={{ margin: 0, fontSize: 15, color: 'var(--cc-gold)', display: 'flex', alignItems: 'center', gap: 6 }}>
          <Sparkles size={15} /> AYAT AI Command Interface
        </h3>
        <div style={{ flex: 1, minHeight: 260, maxHeight: 360, overflowY: 'auto', padding: 10, borderRadius: 8, background: 'var(--cc-bg)', border: '1px solid var(--cc-border)', display: 'flex', flexDirection: 'column', gap: 8 }}>
          {messages.length === 0 && <div style={{ fontSize: 12, color: 'var(--cc-muted)' }}>Assalamu Alaikum Tarik! Issue a system command, ask about status, or create an agent/skill.</div>}
          {messages.map((m) => (
            <div key={m.id} style={{ alignSelf: m.role === 'user' ? 'flex-end' : 'flex-start', maxWidth: '88%', padding: '8px 10px', borderRadius: 8, background: m.role === 'user' ? 'var(--cc-emerald)' : 'var(--cc-surface-alt)', fontSize: 12 }}>
              <div style={{ fontSize: 10, color: 'var(--cc-gold)', fontWeight: 700 }}>{m.role === 'user' ? 'TARIK' : 'AYAT'} · {m.model_used || m.language}</div>
              <div>{m.content}</div>
            </div>
          ))}
        </div>
        <div style={{ display: 'flex', gap: 8 }}>
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && sendCommand()}
            placeholder="Command AYAT (e.g., check Qibla, summarize system health, plan workflow)..."
            style={{ flex: 1, padding: '8px 10px', borderRadius: 8, border: '1px solid var(--cc-border)', background: 'var(--cc-bg)', color: 'var(--cc-text)', fontSize: 13 }}
          />
          <button onClick={sendCommand} disabled={busy} style={{ padding: '8px 14px', borderRadius: 8, border: 'none', background: 'var(--cc-gold)', color: '#171A1E', fontWeight: 700, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 5 }}>
            <Send size={14} /> {busy ? '...' : 'Run'}
          </button>
        </div>
      </div>

      <div style={{ display: 'grid', gap: 10, alignContent: 'start' }}>
        <h3 style={{ margin: 0, fontSize: 15, color: 'var(--cc-gold)', display: 'flex', alignItems: 'center', gap: 6 }}>
          <Bot size={15} /> Execution Progress &amp; Approvals
        </h3>
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
          <button onClick={() => dispatchAgentTask('System health audit', 'DASH', 'status')} style={quickBtn}><Play size={11} /> Run DASH Audit</button>
          <button onClick={() => dispatchAgentTask('Install external connector', 'VESK', 'install')} style={quickBtn}><XCircle size={11} /> Test Approval Gate</button>
        </div>
        {lastTrace && (
          <div style={{ padding: 8, borderRadius: 8, background: 'var(--cc-bg)', border: '1px solid var(--cc-border)', fontSize: 11 }}>
            <b>Last Execution:</b> {lastTrace.model_used} ({lastTrace.provider_mode}) · {lastTrace.latency_ms}ms · Emotion: {lastTrace.emotion?.emotion}
          </div>
        )}
        <div style={{ display: 'grid', gap: 6, maxHeight: 260, overflowY: 'auto' }}>
          {tasks.map((t) => (
            <div key={t.id} style={{ padding: 8, borderRadius: 6, background: 'var(--cc-surface-alt)', border: '1px solid var(--cc-border)', fontSize: 11, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span><b>[{t.agent_id}]</b> {t.title} · <b style={{ color: t.status === 'WAITING_APPROVAL' ? '#D9A441' : '#38B889' }}>{t.status}</b></span>
              {t.status === 'WAITING_APPROVAL' && (
                <button onClick={() => approveTask(t.id)} style={{ padding: '3px 8px', borderRadius: 4, border: 'none', background: '#38B889', color: '#171A1E', fontWeight: 700, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                  <Check size={11} /> Approve
                </button>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

const quickBtn: React.CSSProperties = {
  padding: '5px 9px',
  borderRadius: 6,
  border: '1px solid var(--cc-border)',
  background: 'var(--cc-surface-alt)',
  color: 'var(--cc-text)',
  fontSize: 11,
  cursor: 'pointer',
  display: 'inline-flex',
  alignItems: 'center',
  gap: 5,
}
