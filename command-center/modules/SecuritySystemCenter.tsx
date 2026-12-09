import React, { useEffect, useState } from 'react'
import { Download, Moon, RefreshCw, Shield, Sun } from 'lucide-react'
import { AyatClient } from '../services/ayatClient'
import { ThemeMode } from '../state/store'

interface Props {
  client: AyatClient
  backendUrl: string
  token: string
  theme: ThemeMode
  minimizeToTray: boolean
  onSaveConfig: (url: string, tok: string) => void
  onToggleTheme: () => void
  onToggleTray: () => void
  onResetWindows: () => void
  onError: (msg: string) => void
}

export const SecuritySystemCenter: React.FC<Props> = ({
  client,
  backendUrl,
  token,
  theme,
  minimizeToTray,
  onSaveConfig,
  onToggleTheme,
  onToggleTray,
  onResetWindows,
  onError,
}) => {
  const [urlInput, setUrlInput] = useState(backendUrl)
  const [tokInput, setTokInput] = useState(token)
  const [backups, setBackups] = useState<any[]>([])
  const [healthInfo, setHealthInfo] = useState<any>(null)

  const refresh = async () => {
    try {
      const h = await client.get('/api/health')
      setHealthInfo(h)
      const b = await client.get('/api/backup')
      setBackups(b.backups || [])
    } catch (e: any) {
      onError(e.message)
    }
  }

  useEffect(() => {
    refresh()
  }, [])

  const createBackup = async () => {
    await client.post('/api/backup')
    refresh()
  }

  const downloadDiagnostics = async () => {
    const d = await client.get('/api/observability/export')
    const blob = new Blob([JSON.stringify(d, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `ayat-cc-diagnostics-${Date.now()}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div style={{ display: 'grid', gap: 14 }}>
      <h3 style={{ margin: 0, fontSize: 16, color: 'var(--cc-gold)', display: 'flex', alignItems: 'center', gap: 6 }}>
        <Shield size={16} /> Security, Auth, Backups &amp; System Management
      </h3>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: 10 }}>
        <div style={cardStyle}>
          <b style={{ fontSize: 12, color: 'var(--cc-gold)' }}>Backend Connection &amp; Auth</b>
          <input value={urlInput} onChange={(e) => setUrlInput(e.target.value)} placeholder="Backend URL (blank = same-origin)" style={inpStyle} />
          <input value={tokInput} onChange={(e) => setTokInput(e.target.value)} placeholder="Session Bearer Token..." style={inpStyle} />
          <button onClick={() => onSaveConfig(urlInput, tokInput)} style={btnPri}>Save &amp; Connect</button>
          {healthInfo && <div style={{ fontSize: 11, color: '#38B889' }}>Connected: {healthInfo.product} ({healthInfo.creator})</div>}
        </div>

        <div style={cardStyle}>
          <b style={{ fontSize: 12, color: 'var(--cc-gold)' }}>Desktop Experience &amp; Tray</b>
          <button onClick={onToggleTheme} style={btnSec}>
            {theme === 'dark' ? <Sun size={13} /> : <Moon size={13} />} Theme: {theme.toUpperCase()}
          </button>
          <label style={{ fontSize: 12, display: 'flex', alignItems: 'center', gap: 8 }}>
            <input type="checkbox" checked={minimizeToTray} onChange={onToggleTray} />
            Minimize to System Tray on close
          </label>
          <button onClick={onResetWindows} style={btnSec}><RefreshCw size={12} /> Reset Window Layout</button>
        </div>
      </div>

      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
        <button onClick={createBackup} style={btnPri}>Create SQLite Backup</button>
        <button onClick={downloadDiagnostics} style={btnSec}><Download size={12} /> Export Diagnostics Bundle</button>
      </div>

      {backups.length > 0 && (
        <div style={{ display: 'grid', gap: 4, fontSize: 11 }}>
          {backups.map((b) => (
            <div key={b.file} style={{ padding: 6, borderRadius: 6, background: 'var(--cc-surface-alt)', display: 'flex', justifyContent: 'space-between' }}>
              <span>{b.file}</span>
              <span style={{ color: 'var(--cc-muted)' }}>{b.size_kb} KB</span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

const cardStyle: React.CSSProperties = { padding: 12, borderRadius: 10, background: 'var(--cc-surface-alt)', border: '1px solid var(--cc-border)', display: 'grid', gap: 8 }
const inpStyle: React.CSSProperties = { padding: '6px 9px', borderRadius: 6, border: '1px solid var(--cc-border)', background: 'var(--cc-bg)', color: 'var(--cc-text)', fontSize: 12 }
const btnPri: React.CSSProperties = { padding: '6px 12px', borderRadius: 6, border: 'none', background: 'var(--cc-gold)', color: '#171A1E', fontWeight: 700, cursor: 'pointer', fontSize: 12 }
const btnSec: React.CSSProperties = { padding: '6px 10px', borderRadius: 6, border: '1px solid var(--cc-border)', background: 'var(--cc-bg)', color: 'var(--cc-text)', cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 6, fontSize: 12 }
