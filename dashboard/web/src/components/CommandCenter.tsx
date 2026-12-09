import React, { useCallback, useEffect, useState } from 'react'
const useAutoAnimate = <T extends HTMLElement = HTMLDivElement>() => [React.useRef<T | null>(null)] as const
import {
  Activity,
  AlertTriangle,
  Bot,
  Brain,
  Check,
  Database,
  Plug,
  RefreshCw,
  Shield,
} from 'lucide-react'
import { StaggerGrid, StaggerItem } from '../visual/MotionShell'

interface Props {
  authHeaders: () => HeadersInit
  hasToken: boolean
  onError: (msg: string) => void
  onOpenSection: (id: string) => void
  onOpenWindow: (id: any, title: string) => void
  companion: React.ReactNode
  conversation: React.ReactNode
  companionState?: string
}

type LoadState = 'idle' | 'loading' | 'ready' | 'error' | 'auth'

function statusColor(s: string | undefined): string {
  const u = String(s || '').toUpperCase()
  if (['READY', 'CONNECTED', 'COMPLETED', 'OK', 'RUNNING', 'ENABLED', 'HEALTH_CHECKED'].some((x) => u.includes(x))) {
    return '#38B889'
  }
  if (['WAITING', 'PENDING', 'APPROVAL', 'CAUTION', 'AMB', 'PARTIAL'].some((x) => u.includes(x))) {
    return '#D9A441'
  }
  if (['ERROR', 'FAILED', 'DENIED', 'DISCONNECTED'].some((x) => u.includes(x))) {
    return '#D9534F'
  }
  return '#8E9994'
}

const COMPANION_STATES = ['idle', 'listening', 'thinking', 'speaking', 'happy', 'concerned', 'interrupted', 'executing'] as const

/** Main Command Center — cinematic humanoid companion + live backend panels. */
export const CommandCenter: React.FC<Props> = ({
  authHeaders,
  hasToken,
  onError,
  onOpenSection,
  onOpenWindow,
  companion,
  conversation,
  companionState = 'idle',
}) => {
  const [load, setLoad] = useState<LoadState>('idle')
  const [brain, setBrain] = useState<any>(null)
  const [agents, setAgents] = useState<any[]>([])
  const [tasks, setTasks] = useState<any[]>([])
  const [notifs, setNotifs] = useState<any[]>([])
  const [memory, setMemory] = useState<any>(null)
  const [mcp, setMcp] = useState<any[]>([])
  const [logs, setLogs] = useState<any[]>([])
  const [desktop, setDesktop] = useState<any>(null)
  const [conversations, setConversations] = useState<any[]>([])
  const [note, setNote] = useState('')
  const [taskListRef] = useAutoAnimate()
  const [agentListRef] = useAutoAnimate()

  const refresh = useCallback(async () => {
    if (!hasToken) {
      setLoad('auth')
      setNote('Sign in via /login (or paste bearer token in Settings) to load live Command Center data.')
      return
    }
    setLoad('loading')
    setNote('')
    try {
      const h = authHeaders()
      const urls = [
        '/api/brain/status',
        '/api/agents',
        '/api/tasks',
        '/api/notifications',
        '/api/memory/retrieve?q=&limit=8',
        '/api/mcp',
        '/api/logs?limit=12',
        '/api/desktop/status',
        '/api/conversations?limit=8',
      ] as const
      const res = await Promise.all(urls.map((u) => fetch(u, { headers: h })))
      if (res.some((r) => r.status === 401)) {
        setLoad('auth')
        setNote('Unauthorized — authenticate to load live panels.')
        return
      }
      const [b, a, t, n, m, mc, l, d, c] = await Promise.all(
        res.map(async (r) => (r.ok ? r.json() : null)),
      )
      setBrain(b)
      setAgents(a?.agents || [])
      setTasks((t?.tasks || a?.recent_tasks || []).slice(0, 12))
      setNotifs(n?.notifications || n?.items || [])
      setMemory(m)
      setMcp(mc?.servers || [])
      setLogs(l?.logs || l?.events || [])
      setDesktop(d)
      setConversations(c?.conversations || [])
      setLoad('ready')
    } catch (e: any) {
      setLoad('error')
      setNote(e?.message || 'Command Center refresh failed')
      onError(e?.message || 'Command Center refresh failed')
    }
  }, [authHeaders, hasToken, onError])

  useEffect(() => {
    refresh()
    const id = window.setInterval(refresh, 15000)
    return () => window.clearInterval(id)
  }, [refresh])

  const pending = tasks.filter((t) => String(t.status || '').includes('APPROVAL') || String(t.status || '').includes('WAITING'))
  const unread = notifs.filter((n) => !n.read && !n.acked)

  const approve = async (id: string) => {
    const r = await fetch(`/api/tasks/${encodeURIComponent(id)}/approve`, {
      method: 'POST',
      headers: authHeaders(),
    })
    if (!r.ok) {
      onError(`Approve failed HTTP ${r.status}`)
      return
    }
    refresh()
  }

  return (
    <div className="ayat-cc">
      <div className="ayat-cc-toolbar">
        <div>
          <h2 className="ayat-cc-title">Command Center</h2>
          <p className="ayat-cc-sub">
            Live overview of what AYAT is doing — agents, approvals, memory, models, and activity.
            {load === 'loading' ? ' · refreshing…' : load === 'ready' ? ' · live' : ''}
          </p>
        </div>
        <button type="button" className="ayat-btn" onClick={refresh}>
          <RefreshCw size={14} /> Refresh
        </button>
      </div>

      {note && (
        <div className={`ayat-cc-banner ${load === 'error' ? 'err' : 'warn'}`} role="status">
          {note}
        </div>
      )}

      <StaggerGrid className="ayat-cc-grid">
        <StaggerItem className="ayat-cc-cell ayat-cc-hero-companion ayat-card ayat-glass">
          <div className="ayat-cc-cell-h">
            AYAT 3D · {String(companionState).toUpperCase()}
            <span className="ayat-cc-badge">HUMANOID</span>
          </div>
          <div className="ayat-cc-state-pills" role="status" aria-label="Companion state">
            {COMPANION_STATES.map((s) => (
              <span key={s} className={`ayat-cc-pill ${companionState === s ? 'active' : ''}`}>
                {s}
              </span>
            ))}
          </div>
          <div className="ayat-cc-companion-body">{companion}</div>
        </StaggerItem>

        <StaggerItem className="ayat-cc-cell ayat-cc-hero-chat ayat-card ayat-glass">
          <div className="ayat-cc-cell-h">Conversation</div>
          {conversation}
          <div className="ayat-cc-cell-h" style={{ marginTop: 10 }}>
            Recent sessions
          </div>
          {!conversations.length ? (
            <p className="ayat-cc-empty">No saved conversations yet — chat below to create one.</p>
          ) : (
            <div className="ayat-cc-stack">
              {conversations.slice(0, 6).map((c) => (
                <div key={c.id} className="ayat-cc-row">
                  <div>
                    <div className="ayat-cc-row-title">{c.title || c.id}</div>
                    <div className="ayat-cc-row-meta">
                      {c.language || 'Hinglish'}
                      {c.summary ? ` · ${String(c.summary).slice(0, 48)}` : ''}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </StaggerItem>

        <StaggerItem className="ayat-cc-cell ayat-card ayat-glass">
          <div className="ayat-cc-cell-h">
            <Brain size={14} /> Models &amp; providers
            <button type="button" className="ayat-linkish" onClick={() => onOpenSection('brain')}>
              Open
            </button>
          </div>
          {!brain ? (
            <p className="ayat-cc-empty">{load === 'auth' ? 'Authenticate to view brain status.' : 'No brain payload yet.'}</p>
          ) : (
            <div className="ayat-cc-stack">
              {(brain.roles || []).slice(0, 6).map((r: any) => (
                <div key={r.key || r.title} className="ayat-cc-row">
                  <div>
                    <div className="ayat-cc-row-title">{r.title || r.key}</div>
                    <div className="ayat-cc-row-meta">{r.model} · {r.purpose}</div>
                  </div>
                  <span style={{ color: statusColor(r.state) }}>{r.state || 'UNKNOWN'}</span>
                </div>
              ))}
              {!brain.roles?.length && (
                <pre className="ayat-cc-pre">{JSON.stringify(brain, null, 2).slice(0, 600)}</pre>
              )}
            </div>
          )}
        </StaggerItem>

        <StaggerItem className="ayat-cc-cell ayat-card ayat-glass">
          <div className="ayat-cc-cell-h">
            <Bot size={14} /> Agents on duty
            <button type="button" className="ayat-linkish" onClick={() => onOpenSection('office')}>
              Office
            </button>
          </div>
          {!agents.length ? (
            <p className="ayat-cc-empty">No agents returned from `/api/agents`.</p>
          ) : (
            <div className="ayat-cc-agent-grid" ref={agentListRef}>
              {agents.map((a) => (
                <button
                  key={a.id}
                  type="button"
                  className="ayat-cc-agent"
                  onClick={() => onOpenSection('office')}
                >
                  <div className="ayat-cc-row-title">{a.name || a.id}</div>
                  <div className="ayat-cc-row-meta">{a.role || a.profile || 'specialist'}</div>
                  <div style={{ color: statusColor(a.status || a.state), fontSize: 11, fontWeight: 700 }}>
                    {String(a.status || a.state || 'idle').toUpperCase()}
                    {a.stale ? ' (STALE)' : ''}
                  </div>
                  {a.task_name && (
                    <div className="ayat-cc-row-meta" style={{ marginTop: 4 }}>
                      {String(a.task_name).slice(0, 64)}
                    </div>
                  )}
                </button>
              ))}
            </div>
          )}
        </StaggerItem>

        <StaggerItem className="ayat-cc-cell ayat-card ayat-glass">
          <div className="ayat-cc-cell-h">
            <Shield size={14} /> Pending approvals
            <span className="ayat-cc-badge">{pending.length}</span>
          </div>
          {!pending.length ? (
            <p className="ayat-cc-empty">No tasks waiting for approval.</p>
          ) : (
            <div className="ayat-cc-stack" ref={taskListRef}>
              {pending.map((t) => (
                <div key={t.id} className="ayat-cc-row">
                  <div>
                    <div className="ayat-cc-row-title">[{t.agent_id}] {t.title}</div>
                    <div className="ayat-cc-row-meta">{t.status}</div>
                  </div>
                  <button type="button" className="ayat-btn ayat-btn-active" onClick={() => approve(t.id)}>
                    <Check size={12} /> Approve
                  </button>
                </div>
              ))}
            </div>
          )}
        </StaggerItem>

        <StaggerItem className="ayat-cc-cell ayat-card ayat-glass">
          <div className="ayat-cc-cell-h">
            <Activity size={14} /> Workflows &amp; tasks
            <button type="button" className="ayat-linkish" onClick={() => onOpenSection('agents')}>
              Manage
            </button>
          </div>
          {!tasks.length ? (
            <p className="ayat-cc-empty">No recent tasks. Dispatch from Agents &amp; Tasks.</p>
          ) : (
            <div className="ayat-cc-stack">
              {tasks.slice(0, 8).map((t) => (
                <div key={t.id} className="ayat-cc-row">
                  <div>
                    <div className="ayat-cc-row-title">{t.title}</div>
                    <div className="ayat-cc-row-meta">{t.agent_id} · {t.action || t.kind || 'task'}</div>
                  </div>
                  <span style={{ color: statusColor(t.status) }}>{t.status}</span>
                </div>
              ))}
            </div>
          )}
        </StaggerItem>

        <StaggerItem className="ayat-cc-cell ayat-card ayat-glass">
          <div className="ayat-cc-cell-h">
            <AlertTriangle size={14} /> Alerts
            <button type="button" className="ayat-linkish" onClick={() => onOpenWindow('notifications', 'Notifications')}>
              All
            </button>
          </div>
          {!notifs.length ? (
            <p className="ayat-cc-empty">
              {unread.length ? `${unread.length} unread` : 'No notifications from `/api/notifications`.'}
            </p>
          ) : (
            <div className="ayat-cc-stack">
              {notifs.slice(0, 6).map((n, i) => (
                <div key={n.id || i} className="ayat-cc-row">
                  <div>
                    <div className="ayat-cc-row-title">{n.title || n.message || n.text || 'Alert'}</div>
                    <div className="ayat-cc-row-meta">{n.level || n.severity || n.created_at || ''}</div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </StaggerItem>

        <StaggerItem className="ayat-cc-cell ayat-card ayat-glass">
          <div className="ayat-cc-cell-h">
            <Database size={14} /> Memory snapshot
            <button type="button" className="ayat-linkish" onClick={() => onOpenSection('memory')}>
              Explore
            </button>
          </div>
          {!memory ? (
            <p className="ayat-cc-empty">Memory retrieve unavailable.</p>
          ) : (
            <div className="ayat-cc-stack">
              {(memory.items || memory.results || []).slice(0, 5).map((it: any, i: number) => (
                <div key={it.id || i} className="ayat-cc-row">
                  <div>
                    <div className="ayat-cc-row-title">{it.key || it.title || it.domain || 'memory'}</div>
                    <div className="ayat-cc-row-meta">
                      {(it.provenance || it.source || it.domain || '').toString()} ·{' '}
                      {String(it.value || it.snippet || it.text || '').slice(0, 80)}
                    </div>
                  </div>
                </div>
              ))}
              {!memory.items?.length && !memory.results?.length && (
                <p className="ayat-cc-empty">No memory hits for empty query — open Memory to search.</p>
              )}
            </div>
          )}
        </StaggerItem>

        <StaggerItem className="ayat-cc-cell ayat-card ayat-glass">
          <div className="ayat-cc-cell-h">
            <Plug size={14} /> MCP &amp; desktop
            <button type="button" className="ayat-linkish" onClick={() => onOpenSection('mcp')}>
              MCP
            </button>
          </div>
          <div className="ayat-cc-stack">
            <div className="ayat-cc-row">
              <div className="ayat-cc-row-title">MCP servers</div>
              <span style={{ color: '#C5A46D' }}>{mcp.length}</span>
            </div>
            {mcp.slice(0, 4).map((s) => (
              <div key={s.id || s.name} className="ayat-cc-row">
                <div className="ayat-cc-row-meta">{s.name || s.id}</div>
                <span style={{ color: statusColor(s.status || s.state) }}>{s.status || s.state || 'REGISTERED'}</span>
              </div>
            ))}
            {desktop && (
              <div className="ayat-cc-row">
                <div>
                  <div className="ayat-cc-row-title">Desktop browser</div>
                  <div className="ayat-cc-row-meta">{desktop.browser?.status} · {desktop.browser?.engine || 'none'}</div>
                </div>
              </div>
            )}
          </div>
        </StaggerItem>

        <StaggerItem className="ayat-cc-cell ayat-cc-wide ayat-card ayat-glass">
          <div className="ayat-cc-cell-h">
            <Activity size={14} /> Recent activity
            <button type="button" className="ayat-linkish" onClick={() => onOpenWindow('logs', 'Logs & Activity Center')}>
              Open Logs
            </button>
          </div>
          {!logs.length ? (
            <p className="ayat-cc-empty">No log events yet.</p>
          ) : (
            <div className="ayat-cc-stack">
              {logs.slice(0, 8).map((ev: any, i: number) => (
                <div key={ev.id || i} className="ayat-cc-row-meta">
                  {String(ev.message || ev.event || ev.text || JSON.stringify(ev)).slice(0, 140)}
                </div>
              ))}
            </div>
          )}
        </StaggerItem>
      </StaggerGrid>
    </div>
  )
}
