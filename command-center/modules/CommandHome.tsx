import React, { useEffect, useState } from 'react'
import { Activity, Bot, Cpu, Database, HardDrive, Mic, Plug, RefreshCw, ShieldAlert, Smartphone, Zap } from 'lucide-react'
import { AyatClient } from '../services/ayatClient'
import { getNativeSystemInfo, NativeSystemInfo } from '../native-bridge/bridge'
import { ShortcutItem } from '../state/store'

interface Props {
  client: AyatClient
  shortcuts: ShortcutItem[]
  onOpenModule: (moduleId: string) => void
  onError: (msg: string) => void
}

export const CommandHome: React.FC<Props> = ({ client, shortcuts, onOpenModule, onError }) => {
  const [overview, setOverview] = useState<any>(null)
  const [nativeInfo, setNativeInfo] = useState<NativeSystemInfo | null>(null)
  const [loading, setLoading] = useState(false)

  const refresh = async () => {
    setLoading(true)
    try {
      const [ov, nat] = await Promise.all([
        client.get('/api/cc/overview'),
        getNativeSystemInfo(),
      ])
      setOverview(ov)
      setNativeInfo(nat)
      onError('')
    } catch (e: any) {
      onError(e.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    refresh()
  }, [])

  const sys = overview?.system || {}

  return (
    <div style={{ display: 'grid', gap: 16 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 8 }}>
        <div>
          <h2 style={{ margin: 0, fontSize: 18, color: 'var(--cc-gold)' }}>AYAT Command Center Home</h2>
          <div style={{ fontSize: 12, color: 'var(--cc-muted)' }}>
            Live operational telemetry across AYAT Brain, Agents, Devices, Voice, Memory &amp; Host OS
          </div>
        </div>
        <button onClick={refresh} disabled={loading} style={{ padding: '7px 12px', borderRadius: 8, border: '1px solid var(--cc-border)', background: 'var(--cc-surface-alt)', color: 'var(--cc-gold)', fontWeight: 600, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 6 }}>
          <RefreshCw size={13} /> {loading ? 'Refreshing...' : 'Refresh Telemetry'}
        </button>
      </div>

      {/* Configurable Command Shortcuts */}
      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
        {shortcuts.map((sc) => (
          <button
            key={sc.id}
            onClick={() => onOpenModule(sc.moduleId)}
            style={{ padding: '7px 12px', borderRadius: 8, border: '1px solid var(--cc-border)', background: 'var(--cc-surface-alt)', color: 'var(--cc-text)', fontSize: 12, fontWeight: 600, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 6 }}
          >
            <Zap size={13} color="var(--cc-gold)" /> {sc.label}
          </button>
        ))}
      </div>

      {!overview ? (
        <div style={{ padding: 18, borderRadius: 10, background: 'var(--cc-surface-alt)', border: '1px solid var(--cc-border)', fontSize: 13, color: 'var(--cc-muted)' }}>
          Authenticate with a session bearer token in Security &amp; System Center (or via `/login`) to stream live telemetry.
        </div>
      ) : (
        <>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(210px, 1fr))', gap: 10 }}>
            <div style={cardStyle}>
              <div style={cardHead}><Cpu size={14} color="#38B889" /> AYAT Brain &amp; Model</div>
              <div style={cardVal}>{overview.brain?.active_provider || 'Configured'}</div>
              <div style={cardSub}>Roles: {(overview.brain?.roles || []).length} · Fallback: Ready</div>
            </div>
            <div style={cardStyle}>
              <div style={cardHead}><HardDrive size={14} color="#C5A46D" /> System Resources</div>
              <div style={cardVal}>CPU {sys.cpu_percent ?? '--'}% · RAM {sys.memory_percent ?? '--'}%</div>
              <div style={cardSub}>Disk {sys.disk_percent ?? '--'}% · {nativeInfo ? `${nativeInfo.cpu_count} Cores (${nativeInfo.host_name})` : 'Host Online'}</div>
            </div>
            <div style={cardStyle}>
              <div style={cardHead}><Bot size={14} color="#38B889" /> Agents &amp; Tasks</div>
              <div style={cardVal}>{overview.agents_count} Agents · {overview.tasks?.queued ?? 0} Queued</div>
              <div style={cardSub}>Pending Approvals: <b style={{ color: overview.tasks?.pending_approval ? '#D9A441' : '#38B889' }}>{overview.tasks?.pending_approval ?? 0}</b></div>
            </div>
            <div style={cardStyle}>
              <div style={cardHead}><Plug size={14} color="#C5A46D" /> Skills &amp; MCP</div>
              <div style={cardVal}>{overview.skills?.ready ?? 0}/{overview.skills?.total ?? 0} Skills</div>
              <div style={cardSub}>MCP Active: {overview.mcp?.active ?? 0}/{overview.mcp?.total ?? 0} · Actions: {overview.actions_count}</div>
            </div>
            <div style={cardStyle}>
              <div style={cardHead}><Mic size={14} color="#38B889" /> Voice Engine</div>
              <div style={cardVal}>{overview.voice?.vexyl_online ? 'VEXYL ONLINE' : 'SAPI / Fallback'}</div>
              <div style={cardSub}>Mics: {overview.voice?.inputs ?? 0} · Speakers: {overview.voice?.outputs ?? 0}</div>
            </div>
            <div style={cardStyle}>
              <div style={cardHead}><Smartphone size={14} color="#C5A46D" /> Devices &amp; Memory</div>
              <div style={cardVal}>{overview.devices?.connected ?? 0}/{overview.devices?.total ?? 0} Connected</div>
              <div style={cardSub}>Memory: {overview.memory?.entries ?? 0} facts · {overview.memory?.conversations ?? 0} chats</div>
            </div>
          </div>

          {/* Live Activity Timeline & Recent Errors */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: 12 }}>
            <div style={{ padding: 12, borderRadius: 10, background: 'var(--cc-surface-alt)', border: '1px solid var(--cc-border)' }}>
              <div style={{ fontWeight: 700, fontSize: 13, color: 'var(--cc-gold)', marginBottom: 8, display: 'flex', alignItems: 'center', gap: 6 }}>
                <Activity size={14} /> Live Activity Timeline
              </div>
              <div style={{ display: 'grid', gap: 6, maxHeight: 230, overflowY: 'auto' }}>
                {(overview.recent_events || []).map((ev: any) => (
                  <div key={ev.id} style={{ fontSize: 11, padding: 7, borderRadius: 6, background: 'var(--cc-bg)', borderLeft: `3px solid ${ev.severity === 'ERROR' ? '#D9534F' : '#38B889'}` }}>
                    <b>[{ev.source}/{ev.component}]</b> {ev.status} — {ev.detail}
                  </div>
                ))}
              </div>
            </div>

            <div style={{ padding: 12, borderRadius: 10, background: 'var(--cc-surface-alt)', border: '1px solid var(--cc-border)' }}>
              <div style={{ fontWeight: 700, fontSize: 13, color: '#D9A441', marginBottom: 8, display: 'flex', alignItems: 'center', gap: 6 }}>
                <ShieldAlert size={14} /> Recent Errors &amp; Pending Approvals
              </div>
              <div style={{ display: 'grid', gap: 6, maxHeight: 230, overflowY: 'auto' }}>
                {(overview.recent_errors || []).length === 0 ? (
                  <div style={{ fontSize: 12, color: '#38B889' }}>No recent system errors recorded.</div>
                ) : (
                  (overview.recent_errors || []).map((err: any) => (
                    <div key={err.id} style={{ fontSize: 11, padding: 7, borderRadius: 6, background: 'var(--cc-bg)', borderLeft: '3px solid #D9534F' }}>
                      <b>{err.component}:</b> {err.detail}
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  )
}

const cardStyle: React.CSSProperties = {
  padding: 12,
  borderRadius: 10,
  background: 'var(--cc-surface-alt)',
  border: '1px solid var(--cc-border)',
  display: 'grid',
  gap: 4,
}
const cardHead: React.CSSProperties = { fontSize: 11, color: 'var(--cc-muted)', display: 'flex', alignItems: 'center', gap: 6, fontWeight: 600 }
const cardVal: React.CSSProperties = { fontSize: 15, fontWeight: 700, color: 'var(--cc-text)' }
const cardSub: React.CSSProperties = { fontSize: 11, color: 'var(--cc-muted)' }
