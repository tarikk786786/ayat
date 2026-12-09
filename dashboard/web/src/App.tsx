import React, { useEffect, useState } from 'react'
import { AyatCore3D, AyatGesture, AyatOutfit, AyatState, AyatVisualMode } from './components/AyatCore3D'
import { AyatMotionRoot, FadeSlideIn, SupportOrb, useVisualExperience } from './visual'
import { FloatingWindow, WinState } from './components/FloatingWindow'
import { MusicStudio } from './components/MusicStudio'
import { SmartHomeCenter } from './components/SmartHomeCenter'
import { ApiMarketplace } from './components/ApiMarketplace'
import { CapabilityCenter } from './components/CapabilityCenter'
import { CommandCenter } from './components/CommandCenter'
import { ConversationPanel } from './components/ConversationPanel'
import { EvolvePanel } from './components/EvolvePanel'
import { OrganisationOffice } from './components/OrganisationOffice'
import {
  AgentsTasksPanel,
  FileManagerPanel,
  McpAutomationsPanel,
  MemoryExplorerPanel,
  SecurityBackupPanel,
  VoiceStudioPanel,
} from './components/OsWorkspaces'
import {
  Activity,
  Bell,
  Blocks,
  Bot,
  Brain,
  Compass,
  Database,
  Download,
  FolderOpen,
  Globe,
  Home,
  Layers,
  Mic,
  Music,
  Newspaper,
  Plug,
  Rocket,
  Search,
  Settings,
  Smartphone,
  Terminal,
} from 'lucide-react'

type Section = 'core' | 'office' | 'brain' | 'voice' | 'memory' | 'agents' | 'skills' | 'discovery' | 'evolve' | 'mcp' | 'files' | 'settings'
type AppWinId = 'terminal' | 'news' | 'logs' | 'devices' | 'backend_intel' | 'notifications' | 'music' | 'smarthome' | 'marketplace' | 'cap_center'

const LAYOUT_KEY = 'ayat_os_windows_v1'

export function App() {
  const [section, setSection] = useState<Section>('core')
  const [workspace, setWorkspace] = useState<number>(1)
  const [ayatState, setAyatState] = useState<AyatState>('idle')
  const [avatarOutfit, setAvatarOutfit] = useState<AyatOutfit>('emerald_gold')
  const [avatarHijab, setAvatarHijab] = useState<boolean>(true)
  const [avatarGesture, setAvatarGesture] = useState<AyatGesture>('salaam')
  const [audioLevel, setAudioLevel] = useState<number>(0)
  const [reducedMotion, setReducedMotion] = useState<boolean>(false)
  const [force2D, setForce2D] = useState<boolean>(false)
  const [health, setHealth] = useState<{ ok: boolean; product?: string; creator?: string } | null>(null)
  const [searchQ, setSearchQ] = useState('')
  const [token, setToken] = useState(() => sessionStorage.getItem('ayat_token') || sessionStorage.getItem('jarvis_token') || '')
  const [brainData, setBrainData] = useState<any>(null)
  const [modelsData, setModelsData] = useState<any>(null)
  const [skillsData, setSkillsData] = useState<any>(null)
  const [newSkillName, setNewSkillName] = useState('')
  const [newSkillPurpose, setNewSkillPurpose] = useState('')
  const [discoverData, setDiscoverData] = useState<any>(null)
  const [errorMsg, setErrorMsg] = useState('')

  // Voice settings shared with ConversationPanel
  const [preferredVoice, setPreferredVoice] = useState('')
  const [voiceStyle, setVoiceStyle] = useState('warm')
  const [voiceSpeed, setVoiceSpeed] = useState(1.0)

  // Floating Desktop Windows with persistent layout
  const [visualMode, setVisualMode] = useState<AyatVisualMode>('avatar')
  const [windows, setWindows] = useState<WinState[]>(() => {
    try {
      const saved = localStorage.getItem(LAYOUT_KEY)
      return saved ? JSON.parse(saved) : []
    } catch {
      return []
    }
  })
  const [topZ, setTopZ] = useState(20)
  const [termCmd, setTermCmd] = useState('Get-Date')
  const [termHistory, setTermHistory] = useState<string[]>([])
  const [termHistIdx, setTermHistIdx] = useState(-1)
  const [termOut, setTermOut] = useState<any>(null)
  const [newsCat, setNewsCat] = useState('World')
  const [newsData, setNewsData] = useState<any>(null)
  const [newsSummary, setNewsSummary] = useState('')
  const [logsData, setLogsData] = useState<any[]>([])
  const [devicesData, setDevicesData] = useState<any[]>([])
  const [devName, setDevName] = useState('Tarik Android')
  const [notifData, setNotifData] = useState<any[]>([])
  const [obsTab, setObsTab] = useState<'architecture' | 'traces' | 'databases' | 'routes' | 'system'>('architecture')
  const [obsArch, setObsArch] = useState<any>(null)
  const [obsTraces, setObsTraces] = useState<any[]>([])
  const [obsDbs, setObsDbs] = useState<any[]>([])
  const [obsRoutes, setObsRoutes] = useState<any[]>([])
  const [obsSys, setObsSys] = useState<any>(null)

  const vxe = useVisualExperience()

  useEffect(() => {
    const mq = window.matchMedia('(prefers-reduced-motion: reduce)')
    setReducedMotion(mq.matches)
    vxe.setReducedMotion(mq.matches)
    vxe.refreshQuality()
    fetch('/api/health')
      .then((r) => r.json())
      .then((d) => setHealth(d))
      .catch(() => setHealth({ ok: false }))
  }, [])

  useEffect(() => {
    vxe.setSessionState(ayatState)
  }, [ayatState])

  useEffect(() => {
    vxe.setAudioLevel(audioLevel)
  }, [audioLevel])

  useEffect(() => {
    vxe.setReducedMotion(reducedMotion)
  }, [reducedMotion])

  useEffect(() => {
    vxe.setForce2D(force2D)
  }, [force2D])

  useEffect(() => {
    try {
      localStorage.setItem(LAYOUT_KEY, JSON.stringify(windows))
    } catch {}
  }, [windows])

  const authHeaders = (): HeadersInit =>
    token ? { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' } : { 'Content-Type': 'application/json' }

  const openWindow = (id: AppWinId, title: string) => {
    const z = topZ + 1
    setTopZ(z)
    setWindows((prev) => {
      const existing = prev.find((w) => w.id === id)
      if (existing) {
        return prev.map((w) => (w.id === id ? { ...w, minimized: false, workspace, z } : w))
      }
      const offset = prev.length * 26
      return [...prev, { id, title, workspace, x: 72 + offset, y: 168 + offset, w: 560, h: 400, minimized: false, maximized: false, z }]
    })
    if (id === 'news') loadNews(newsCat)
    if (id === 'logs') loadLogs()
    if (id === 'devices') loadDevices()
    if (id === 'backend_intel') loadObs(obsTab)
    if (id === 'notifications') loadNotifications()
  }

  const snapWindow = (id: string, side: 'left' | 'right') => {
    const halfW = Math.max(320, Math.floor((window.innerWidth - 36) / 2))
    const h = Math.max(300, window.innerHeight - 160)
    const x = side === 'left' ? 12 : halfW + 24
    setWindows((prev) => prev.map((w) => (w.id === id ? { ...w, maximized: false, x, y: 156, w: halfW, h } : w)))
  }

  const loadObs = async (tab: 'architecture' | 'traces' | 'databases' | 'routes' | 'system') => {
    setObsTab(tab)
    try {
      if (tab === 'architecture') {
        const r = await fetch('/api/observability/architecture', { headers: authHeaders() })
        if (r.ok) setObsArch(await r.json())
      } else if (tab === 'traces') {
        const r = await fetch('/api/observability/traces?limit=40', { headers: authHeaders() })
        if (r.ok) setObsTraces((await r.json()).traces || [])
      } else if (tab === 'databases') {
        const r = await fetch('/api/observability/databases', { headers: authHeaders() })
        if (r.ok) setObsDbs((await r.json()).databases || [])
      } else if (tab === 'routes') {
        const r = await fetch('/api/observability/routes', { headers: authHeaders() })
        if (r.ok) setObsRoutes((await r.json()).routes || [])
      } else if (tab === 'system') {
        const r = await fetch('/api/observability/system', { headers: authHeaders() })
        if (r.ok) setObsSys(await r.json())
      }
    } catch {}
  }

  const exportObs = async () => {
    try {
      const r = await fetch('/api/observability/export', { headers: authHeaders() })
      if (!r.ok) return
      const blob = new Blob([JSON.stringify(await r.json(), null, 2)], { type: 'application/json' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `ayat-diagnostics-${Date.now()}.json`
      a.click()
      URL.revokeObjectURL(url)
    } catch {}
  }

  const focusWin = (id: string) => {
    const z = topZ + 1
    setTopZ(z)
    setWindows((prev) => prev.map((w) => (w.id === id ? { ...w, z } : w)))
  }

  const loadBrain = async () => {
    setErrorMsg('')
    try {
      const [r1, r2] = await Promise.all([
        fetch('/api/brain/status', { headers: authHeaders() }),
        fetch('/api/models', { headers: authHeaders() }),
      ])
      if (!r1.ok) throw new Error(`HTTP ${r1.status} — sign in via /login or paste bearer token in Settings`)
      setBrainData(await r1.json())
      if (r2.ok) setModelsData(await r2.json())
    } catch (e: any) {
      setErrorMsg(e.message)
    }
  }

  const loadSkills = async () => {
    setErrorMsg('')
    try {
      const r = await fetch('/api/skills', { headers: authHeaders() })
      if (!r.ok) throw new Error(`HTTP ${r.status} — authentication required`)
      setSkillsData(await r.json())
    } catch (e: any) {
      setErrorMsg(e.message)
    }
  }

  const createNewSkill = async () => {
    if (!newSkillName.trim() || !newSkillPurpose.trim()) return
    const r = await fetch('/api/skills/create', {
      method: 'POST',
      headers: authHeaders(),
      body: JSON.stringify({ name: newSkillName, purpose: newSkillPurpose }),
    })
    if (r.ok) {
      setNewSkillName('')
      setNewSkillPurpose('')
      loadSkills()
    }
  }

  const runTerminal = async () => {
    if (!termCmd.trim()) return
    setAyatState('executing')
    setTermHistory((h) => [termCmd, ...h.slice(0, 29)])
    setTermHistIdx(-1)
    try {
      const r = await fetch('/api/terminal/run', { method: 'POST', headers: authHeaders(), body: JSON.stringify({ command: termCmd }) })
      const data = await r.json()
      setTermOut(data)
      setAyatState(data.ok ? 'completed' : 'error')
    } catch (e: any) {
      setTermOut({ ok: false, stderr: e.message })
      setAyatState('error')
    }
  }

  const downloadTerminalLog = () => {
    if (!termOut) return
    const blob = new Blob([JSON.stringify(termOut, null, 2)], { type: 'text/plain' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `ayat-terminal-${Date.now()}.log`
    a.click()
    URL.revokeObjectURL(url)
  }

  const loadNews = async (cat: string) => {
    try {
      const r = await fetch(`/api/news?category=${encodeURIComponent(cat)}`, { headers: authHeaders() })
      if (r.ok) setNewsData(await r.json())
    } catch {}
  }

  const summarizeHeadline = async (title: string) => {
    setNewsSummary('Summarizing with AYAT...')
    try {
      const r = await fetch('/api/chat', {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify({ message: `Summarize this news headline briefly for Tarik in Hinglish/English: ${title}`, conversation_id: 'news_summary' }),
      })
      if (r.ok) {
        const d = await r.json()
        setNewsSummary(d.reply || '')
      }
    } catch {}
  }

  const loadLogs = async () => {
    try {
      const r = await fetch('/api/logs?limit=40', { headers: authHeaders() })
      if (r.ok) setLogsData((await r.json()).events || [])
    } catch {}
  }

  const loadDevices = async () => {
    try {
      const r = await fetch('/api/devices', { headers: authHeaders() })
      if (r.ok) setDevicesData((await r.json()).devices || [])
    } catch {}
  }

  const loadNotifications = async () => {
    try {
      const r = await fetch('/api/notifications', { headers: authHeaders() })
      if (r.ok) setNotifData((await r.json()).notifications || [])
    } catch {}
  }

  const registerDev = async () => {
    const r = await fetch('/api/devices/register', { method: 'POST', headers: authHeaders(), body: JSON.stringify({ name: devName, kind: 'Android' }) })
    if (r.ok) loadDevices()
  }

  const runDiscovery = async () => {
    if (!searchQ.trim()) return
    setAyatState('executing')
    setErrorMsg('')
    try {
      const r = await fetch(`/api/discover?q=${encodeURIComponent(searchQ)}&remote=true`, { headers: authHeaders() })
      if (!r.ok) throw new Error(`HTTP ${r.status} — authentication required`)
      setDiscoverData(await r.json())
      setAyatState('completed')
    } catch (e: any) {
      setErrorMsg(e.message)
      setAyatState('error')
    }
  }

  const navGroups: { label: string; items: { id: Section; label: string; icon: React.ReactNode }[] }[] = [
    {
      label: 'Home',
      items: [
        { id: 'core', label: 'Command Center', icon: <Compass size={14} /> },
        { id: 'office', label: 'AI Office', icon: <Bot size={14} /> },
      ],
    },
    {
      label: 'Intelligence',
      items: [
        { id: 'brain', label: 'AI Brain', icon: <Brain size={14} /> },
        { id: 'voice', label: 'Voice Studio', icon: <Mic size={14} /> },
        { id: 'memory', label: 'Memory', icon: <Database size={14} /> },
        { id: 'agents', label: 'Agents & Tasks', icon: <Bot size={14} /> },
      ],
    },
    {
      label: 'Capabilities',
      items: [
        { id: 'skills', label: 'Skills', icon: <Layers size={14} /> },
        { id: 'discovery', label: 'Discover', icon: <Search size={14} /> },
        { id: 'evolve', label: 'Evolve', icon: <Rocket size={14} /> },
        { id: 'mcp', label: 'MCP & Auto', icon: <Plug size={14} /> },
      ],
    },
    {
      label: 'System',
      items: [
        { id: 'files', label: 'Files', icon: <FolderOpen size={14} /> },
        { id: 'settings', label: 'Settings', icon: <Settings size={14} /> },
      ],
    },
  ]

  const appLaunchers: { id: AppWinId; label: string; icon: React.ReactNode; title: string }[] = [
    { id: 'terminal', label: 'Terminal', icon: <Terminal size={14} />, title: 'PowerShell Terminal' },
    { id: 'news', label: 'News', icon: <Newspaper size={14} />, title: 'News Center' },
    { id: 'logs', label: 'Logs', icon: <Activity size={14} />, title: 'Logs & Activity Center' },
    { id: 'devices', label: 'Devices', icon: <Smartphone size={14} />, title: 'Multi-Device Hub' },
    { id: 'backend_intel', label: 'Monitor', icon: <Database size={14} />, title: 'Live Monitor & Backend Intel' },
    { id: 'music', label: 'Music', icon: <Music size={14} />, title: 'AYAT MUSIC STUDIO' },
    { id: 'smarthome', label: 'Smart Home', icon: <Home size={14} />, title: 'AYAT SMART HOME & IoT' },
    { id: 'marketplace', label: 'API Market', icon: <Globe size={14} />, title: 'AYAT API MARKETPLACE' },
    { id: 'cap_center', label: 'Capabilities', icon: <Blocks size={14} />, title: 'AYAT CAPABILITY CENTER' },
    { id: 'notifications', label: 'Alerts', icon: <Bell size={14} />, title: 'Notifications' },
  ]

  return (
    <AyatMotionRoot>
    <div className="ayat-shell" data-ayat-state={ayatState} data-ayat-vxe-tier={vxe.quality.tier}>
      <header className="ayat-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
          <SupportOrb state={ayatState} level={audioLevel} size={56} />
          <div>
            <div className="ayat-brand-title">AYAT</div>
            <div className="ayat-brand-sub">YOUR WORLD, UNDERSTOOD. · CREATED BY TARIK ISLAM</div>
          </div>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
          {[1, 2, 3].map((ws) => (
            <button key={ws} onClick={() => setWorkspace(ws)} className={`ayat-btn ${workspace === ws ? 'ayat-btn-active' : ''}`} style={{ fontSize: 11, padding: '4px 10px' }}>
              Workspace {ws}
            </button>
          ))}
          <span style={{ fontSize: 11, fontFamily: 'var(--ayat-font-mono)', padding: '4px 11px', borderRadius: 99, border: '1px solid rgba(197,164,109,0.35)', background: health?.ok ? 'var(--ayat-jade-soft)' : 'rgba(217,164,65,0.12)', color: health?.ok ? '#38B889' : '#D9A441' }}>
            {health?.ok ? '● BACKEND CONNECTED' : '○ BACKEND OFFLINE / PREVIEW'}
          </span>
        </div>
      </header>

      <nav aria-label="AYAT Workspace Navigation" className="ayat-nav-rail">
        {navGroups.map((g) => (
          <div key={g.label} className="ayat-nav-group">
            <span className="ayat-nav-group-label">{g.label}</span>
            {g.items.map((it) => (
              <button
                key={it.id}
                onClick={() => {
                  setSection(it.id)
                  if (it.id === 'brain') loadBrain()
                  if (it.id === 'skills') loadSkills()
                }}
                className={`ayat-btn ${section === it.id ? 'ayat-btn-active' : ''}`}
              >
                {it.icon}
                {it.label}
              </button>
            ))}
          </div>
        ))}
        <div className="ayat-nav-group">
          <span className="ayat-nav-group-label">Apps</span>
          {appLaunchers.map((app) => (
            <button
              key={app.id}
              onClick={() => openWindow(app.id, app.title)}
              className="ayat-btn ayat-btn-app"
            >
              {app.icon}
              {app.label}
            </button>
          ))}
        </div>
      </nav>

      {errorMsg && (
        <div role="alert" style={{ margin: '10px 20px 0', padding: '8px 12px', borderRadius: 6, background: 'rgba(217,83,79,0.14)', border: '1px solid #D9534F', color: '#F7F2E7', fontSize: 12 }}>
          {errorMsg}
        </div>
      )}

      <main className={`ayat-main-grid ${section !== 'core' && section !== 'office' ? 'ayat-main-split' : ''}`}>
        {section !== 'core' && section !== 'office' && (
          <section aria-label="Companion strip" className="ayat-card ayat-glass" style={{ display: 'flex', flexDirection: 'column' }}>
            <div className="ayat-companion-toolbar">
              <span style={{ fontSize: 11, fontWeight: 700, letterSpacing: 1.2, color: '#C5A46D' }}>AYAT · {ayatState.toUpperCase()}</span>
              <button type="button" className="ayat-btn" onClick={() => setVisualMode((m) => (m === 'core' ? 'avatar' : 'core'))}>
                {visualMode === 'core' ? 'Avatar' : 'Core'}
              </button>
              <button type="button" className="ayat-btn" title={vxe.quality.reason} onClick={() => vxe.setPreferEco(!vxe.preferEco)}>
                VXE {vxe.preferEco ? 'ECO' : vxe.quality.tier.toUpperCase()}
              </button>
            </div>
            <div style={{ flex: 1, minHeight: 220 }}>
              <AyatCore3D
                state={ayatState}
                mode={visualMode}
                outfit={avatarOutfit}
                hijab={avatarHijab}
                gesture={avatarGesture}
                audioLevel={audioLevel}
                reducedMotion={reducedMotion}
                particleCount={Math.min(vxe.quality.particleCount, 160)}
                force2D={force2D}
                onCoreClick={() => setAyatState((p) => (p === 'idle' ? 'listening' : 'idle'))}
              />
            </div>
          </section>
        )}

        <section aria-label="Workspace Panel" className="ayat-card ayat-glass" style={{ overflowY: 'auto' }}>
          <FadeSlideIn id={section} style={{ minHeight: '100%' }}>
          {section === 'core' && (
            <CommandCenter
              hasToken={Boolean(token)}
              authHeaders={authHeaders}
              onError={setErrorMsg}
              onOpenSection={(id) => {
                setSection(id as Section)
                if (id === 'brain') loadBrain()
                if (id === 'skills') loadSkills()
              }}
              onOpenWindow={openWindow}
              companion={
                <div style={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
                  <div className="ayat-companion-toolbar">
                    <SupportOrb state={ayatState} level={audioLevel} size={48} />
                    <button type="button" className="ayat-btn" onClick={() => setVisualMode((m) => (m === 'core' ? 'avatar' : 'core'))}>
                      {visualMode === 'core' ? 'Show avatar' : 'Show particle core'}
                    </button>
                    <button type="button" className="ayat-btn" onClick={() => setAvatarHijab((h) => !h)}>{avatarHijab ? 'Hijab on' : 'Hijab off'}</button>
                    <button type="button" className="ayat-btn" onClick={() => setAvatarGesture((g) => (g === 'salaam' ? 'namaste' : g === 'namaste' ? 'idle' : 'salaam'))}>
                      {avatarGesture}
                    </button>
                  </div>
                  <div style={{ flex: 1, minHeight: 0 }}>
                    <AyatCore3D
                      state={ayatState}
                      mode={visualMode}
                      outfit={avatarOutfit}
                      hijab={avatarHijab}
                      gesture={avatarGesture}
                      audioLevel={audioLevel}
                      reducedMotion={reducedMotion}
                      particleCount={Math.min(vxe.quality.particleCount, 120)}
                      force2D={force2D}
                      onCoreClick={() => setAyatState((p) => (p === 'idle' ? 'listening' : 'idle'))}
                    />
                  </div>
                </div>
              }
              conversation={
                <ConversationPanel
                  hasToken={Boolean(token)}
                  authHeaders={authHeaders}
                  onStateChange={setAyatState}
                  onAudioLevel={setAudioLevel}
                  onError={setErrorMsg}
                  voiceStyle={voiceStyle}
                  voiceSpeed={voiceSpeed}
                  preferredVoice={preferredVoice}
                />
              }
            />
          )}

          {section === 'office' && <OrganisationOffice authHeaders={authHeaders} onError={setErrorMsg} />}

          {section === 'brain' && (
            <div style={{ display: 'grid', gap: 10 }}>
              <h2 style={{ margin: 0, color: '#C5A46D', fontSize: 16 }}>8-Brain Cognitive Orchestrator &amp; Providers</h2>
              {!brainData ? <p style={{ fontSize: 12, color: '#8E9994' }}>Click AI Brain after authenticating to load live brain status.</p> : (
                <div style={{ display: 'grid', gap: 8 }}>
                  {(brainData.roles || []).map((r: any) => (
                    <div key={r.key} style={{ padding: 10, borderRadius: 6, background: '#171A1E', border: '1px solid rgba(197,164,109,0.2)', display: 'flex', justifyContent: 'space-between' }}>
                      <div>
                        <div style={{ fontWeight: 600, fontSize: 13 }}>{r.title}</div>
                        <div style={{ fontSize: 11, color: '#8E9994' }}>{r.model} · {r.purpose}</div>
                      </div>
                      <span style={{ fontSize: 11, color: r.state === 'READY' ? '#38B889' : '#D9A441' }}>{r.state}</span>
                    </div>
                  ))}
                  {modelsData?.providers && (
                    <div style={{ marginTop: 6, fontSize: 11, color: '#C7C0B0' }}>
                      <b>Providers:</b> {(modelsData.providers || []).map((p: any) => `${p.name} (${p.configured ? 'Configured' : 'Unconfigured'})`).join(' · ')}
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {section === 'voice' && (
            <VoiceStudioPanel
              authHeaders={authHeaders}
              onError={setErrorMsg}
              preferredVoice={preferredVoice}
              setPreferredVoice={setPreferredVoice}
              voiceStyle={voiceStyle}
              setVoiceStyle={setVoiceStyle}
              voiceSpeed={voiceSpeed}
              setVoiceSpeed={setVoiceSpeed}
            />
          )}

          {section === 'memory' && <MemoryExplorerPanel authHeaders={authHeaders} onError={setErrorMsg} />}
          {section === 'agents' && <AgentsTasksPanel authHeaders={authHeaders} onError={setErrorMsg} />}
          {section === 'evolve' && <EvolvePanel authHeaders={authHeaders} onError={setErrorMsg} />}
          {section === 'mcp' && <McpAutomationsPanel authHeaders={authHeaders} onError={setErrorMsg} />}
          {section === 'files' && <FileManagerPanel authHeaders={authHeaders} onError={setErrorMsg} />}

          {section === 'skills' && (
            <div style={{ display: 'grid', gap: 10 }}>
              <h2 style={{ margin: 0, color: '#C5A46D', fontSize: 16 }}>Skill Registry &amp; Sandbox Factory</h2>
              <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                <input value={newSkillName} onChange={(e) => setNewSkillName(e.target.value)} placeholder="Skill name..." style={{ width: 140, padding: 6, borderRadius: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)' }} />
                <input value={newSkillPurpose} onChange={(e) => setNewSkillPurpose(e.target.value)} placeholder="Purpose..." style={{ flex: 1, padding: 6, borderRadius: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)' }} />
                <button onClick={createNewSkill} style={{ padding: '6px 12px', borderRadius: 6, background: '#38B889', color: '#171A1E', border: 'none', fontWeight: 700, cursor: 'pointer' }}>Create Skill</button>
              </div>
              {!skillsData ? <p style={{ fontSize: 12, color: '#8E9994' }}>Authenticate to inspect registered skills.</p> : (
                <div style={{ display: 'grid', gap: 8, maxHeight: 290, overflowY: 'auto' }}>
                  {(skillsData.skills || []).map((s: any) => (
                    <div key={s.name} style={{ padding: 10, borderRadius: 6, background: '#171A1E', border: '1px solid rgba(197,164,109,0.2)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
                      <div>
                        <div style={{ fontWeight: 600, fontSize: 13 }}>{s.name} <span style={{ color: '#38B889', fontSize: 11 }}>({s.status})</span></div>
                        <div style={{ fontSize: 11, color: '#8E9994' }}>{s.purpose}</div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {section === 'discovery' && (
            <div>
              <h2 style={{ margin: '0 0 10px', color: '#C5A46D', fontSize: 16 }}>Multi-Source Capability Discovery</h2>
              <div style={{ display: 'flex', gap: 8, marginBottom: 12 }}>
                <input value={searchQ} onChange={(e) => setSearchQ(e.target.value)} placeholder="Search GitHub, PyPI, npm, Hugging Face..." style={{ flex: 1, padding: 8, borderRadius: 6, border: '1px solid rgba(197,164,109,0.3)', background: '#171A1E', color: '#F7F2E7' }} />
                <button onClick={runDiscovery} style={{ padding: '8px 14px', borderRadius: 6, border: 'none', background: '#C5A46D', color: '#171A1E', fontWeight: 700, cursor: 'pointer' }}>Discover</button>
              </div>
              {discoverData && <pre style={{ fontSize: 11, background: '#171A1E', padding: 10, borderRadius: 6, maxHeight: 280, overflow: 'auto' }}>{JSON.stringify(discoverData, null, 2)}</pre>}
            </div>
          )}

          {section === 'settings' && (
            <SecurityBackupPanel
              authHeaders={authHeaders}
              onError={setErrorMsg}
              token={token}
              setToken={setToken}
              reducedMotion={reducedMotion}
              setReducedMotion={setReducedMotion}
              force2D={force2D}
              setForce2D={setForce2D}
              onResetLayout={() => setWindows([])}
            />
          )}
          </FadeSlideIn>
        </section>
      </main>

      {windows.filter((w) => w.workspace === workspace).map((win) => (
        <FloatingWindow
          key={win.id}
          win={win}
          onFocus={focusWin}
          onMove={(id, x, y) => setWindows((p) => p.map((w) => (w.id === id ? { ...w, x, y } : w)))}
          onSnap={snapWindow}
          onToggleMin={(id) => setWindows((p) => p.map((w) => (w.id === id ? { ...w, minimized: !w.minimized } : w)))}
          onToggleMax={(id) => setWindows((p) => p.map((w) => (w.id === id ? { ...w, maximized: !w.maximized } : w)))}
          onClose={(id) => setWindows((p) => p.filter((w) => w.id !== id))}
        >
          {win.id === 'terminal' && (
            <div style={{ display: 'grid', gap: 8 }}>
              <div style={{ display: 'flex', gap: 6 }}>
                <input
                  value={termCmd}
                  onChange={(e) => setTermCmd(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') runTerminal()
                    if (e.key === 'ArrowUp' && termHistory.length) {
                      const next = Math.min(termHistory.length - 1, termHistIdx + 1)
                      setTermHistIdx(next)
                      setTermCmd(termHistory[next])
                    }
                  }}
                  aria-label="PowerShell Command"
                  style={{ flex: 1, padding: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)', borderRadius: 4, fontFamily: 'monospace' }}
                />
                <button onClick={runTerminal} style={{ padding: '6px 12px', background: '#C5A46D', color: '#171A1E', border: 'none', borderRadius: 4, fontWeight: 700, cursor: 'pointer' }}>Run</button>
                {termOut && (
                  <button onClick={downloadTerminalLog} title="Download Log" style={{ padding: '6px 8px', background: '#171A1E', color: '#38B889', border: '1px solid #38B889', borderRadius: 4, cursor: 'pointer' }}>
                    <Download size={13} />
                  </button>
                )}
              </div>
              {termOut && <pre style={{ fontSize: 11, background: '#171A1E', padding: 8, borderRadius: 4, whiteSpace: 'pre-wrap' }}>{termOut.stdout || termOut.stderr || JSON.stringify(termOut)}</pre>}
            </div>
          )}

          {win.id === 'news' && (
            <div style={{ display: 'grid', gap: 8 }}>
              <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                {['World', 'India', 'Odisha', 'Technology', 'Artificial Intelligence', 'Cybersecurity', 'Science', 'Developer news'].map((c) => (
                  <button key={c} onClick={() => { setNewsCat(c); loadNews(c) }} style={{ fontSize: 11, padding: '4px 8px', borderRadius: 4, border: '1px solid rgba(197,164,109,0.3)', background: newsCat === c ? '#C5A46D' : '#171A1E', color: newsCat === c ? '#171A1E' : '#F7F2E7', cursor: 'pointer' }}>{c}</button>
                ))}
              </div>
              {newsSummary && (
                <div style={{ padding: 8, borderRadius: 6, background: '#103B36', border: '1px solid #C5A46D', fontSize: 12 }}>
                  <b>AYAT Summary:</b> {newsSummary}
                </div>
              )}
              {(newsData?.articles || []).map((a: any, i: number) => (
                <div key={i} style={{ padding: 8, background: '#171A1E', borderRadius: 6, border: '1px solid rgba(197,164,109,0.2)', display: 'flex', justifyContent: 'space-between', gap: 8, alignItems: 'center' }}>
                  <div>
                    <a href={a.link} target="_blank" rel="noreferrer" style={{ color: '#F7F2E7', fontWeight: 600, fontSize: 12, textDecoration: 'none' }}>{a.title}</a>
                    <div style={{ fontSize: 10, color: '#C5A46D', marginTop: 2 }}>{a.source} · {a.published_at}</div>
                  </div>
                  <button onClick={() => summarizeHeadline(a.title)} style={{ fontSize: 10, padding: '4px 7px', borderRadius: 4, background: '#122422', color: '#38B889', border: '1px solid rgba(56,184,137,0.4)', cursor: 'pointer', whiteSpace: 'nowrap' }}>
                    Summarize
                  </button>
                </div>
              ))}
            </div>
          )}

          {win.id === 'logs' && (
            <div style={{ display: 'grid', gap: 6 }}>
              <button onClick={loadLogs} style={{ justifySelf: 'start', padding: '4px 10px', background: '#C5A46D', color: '#171A1E', border: 'none', borderRadius: 4, fontSize: 11, fontWeight: 700, cursor: 'pointer' }}>Refresh Logs</button>
              {logsData.map((ev) => (
                <div key={ev.id} style={{ fontSize: 11, padding: 6, background: '#171A1E', borderRadius: 4, borderLeft: `3px solid ${ev.severity === 'ERROR' ? '#D9534F' : '#38B889'}` }}>
                  <b>[{ev.severity}] {ev.source}/{ev.component}</b> · {ev.status} · {ev.detail}
                </div>
              ))}
            </div>
          )}

          {win.id === 'devices' && (
            <div style={{ display: 'grid', gap: 8 }}>
              <div style={{ display: 'flex', gap: 6 }}>
                <input value={devName} onChange={(e) => setDevName(e.target.value)} style={{ flex: 1, padding: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)', borderRadius: 4 }} />
                <button onClick={registerDev} style={{ padding: '6px 12px', background: '#C5A46D', color: '#171A1E', border: 'none', borderRadius: 4, fontWeight: 700, cursor: 'pointer' }}>Pair Device</button>
              </div>
              {devicesData.map((d) => (
                <div key={d.device_id} style={{ fontSize: 11, padding: 8, background: '#171A1E', borderRadius: 4, display: 'flex', justifyContent: 'space-between' }}>
                  <span>{d.name} ({d.kind})</span>
                  <span style={{ color: d.status === 'CONNECTED' ? '#38B889' : '#D9534F' }}>{d.status}</span>
                </div>
              ))}
            </div>
          )}

          {win.id === 'notifications' && (
            <div style={{ display: 'grid', gap: 6 }}>
              <button onClick={async () => { await fetch('/api/notifications/read', { method: 'POST', headers: authHeaders(), body: '{}' }); loadNotifications() }} style={{ justifySelf: 'start', padding: '4px 10px', background: '#C5A46D', color: '#171A1E', border: 'none', borderRadius: 4, fontSize: 11, fontWeight: 700, cursor: 'pointer' }}>Mark All Read</button>
              {notifData.length === 0 && <div style={{ fontSize: 12, color: '#8E9994' }}>No notifications yet.</div>}
              {notifData.map((n) => (
                <div key={n.id} style={{ padding: 8, background: '#171A1E', borderRadius: 4, fontSize: 11, borderLeft: `3px solid ${n.is_read ? '#475569' : '#C5A46D'}` }}>
                  <b>{n.title}</b> ({n.source}) — {n.body}
                </div>
              ))}
            </div>
          )}

          {win.id === 'backend_intel' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between' }}>
                <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                  {([
                    ['architecture', 'Architecture Map'],
                    ['traces', 'Request Traces'],
                    ['databases', 'Database Explorer'],
                    ['routes', 'API Explorer'],
                    ['system', 'System Resources'],
                  ] as const).map(([key, label]) => (
                    <button
                      key={key}
                      onClick={() => loadObs(key)}
                      style={{ fontSize: 11, padding: '4px 8px', borderRadius: 4, border: '1px solid rgba(197,164,109,0.35)', background: obsTab === key ? '#C5A46D' : '#171A1E', color: obsTab === key ? '#171A1E' : '#F7F2E7', fontWeight: 600, cursor: 'pointer' }}
                    >
                      {label}
                    </button>
                  ))}
                </div>
                <button onClick={exportObs} style={{ fontSize: 11, padding: '4px 8px', borderRadius: 4, border: '1px solid #38B889', background: 'transparent', color: '#38B889', fontWeight: 600, cursor: 'pointer' }}>
                  Export Diagnostics
                </button>
              </div>
              {obsTab === 'architecture' && obsArch && (
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(170px, 1fr))', gap: 8 }}>
                  {(obsArch.nodes || []).map((n: any) => (
                    <div key={n.id} style={{ padding: 8, background: '#171A1E', borderRadius: 6, border: '1px solid rgba(197,164,109,0.25)', fontSize: 11 }}>
                      <div style={{ fontWeight: 700, color: '#C5A46D' }}>{n.label}</div>
                      <div style={{ color: '#94A3B8', fontSize: 10 }}>{n.layer} · <span style={{ color: '#38B889' }}>{n.status}</span></div>
                    </div>
                  ))}
                </div>
              )}
              {obsTab === 'traces' && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 4, maxHeight: 240, overflowY: 'auto' }}>
                  {obsTraces.map((t: any, i: number) => (
                    <div key={i} style={{ padding: 6, background: '#171A1E', borderRadius: 4, fontSize: 11, display: 'flex', justifyContent: 'space-between', gap: 8 }}>
                      <span><b style={{ color: '#C5A46D' }}>{t.method}</b> {t.path}</span>
                      <span style={{ color: t.status_code >= 400 ? '#D9534F' : '#38B889' }}>{t.status_code} · {t.duration_ms}ms</span>
                    </div>
                  ))}
                </div>
              )}
              {obsTab === 'databases' && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                  {obsDbs.map((db: any) => (
                    <div key={db.name} style={{ padding: 8, background: '#171A1E', borderRadius: 6, fontSize: 11 }}>
                      <div style={{ fontWeight: 700, color: '#C5A46D' }}>{db.name} ({db.size_kb} KB)</div>
                      <div style={{ color: '#CBD5E1', marginTop: 4 }}>Tables: {(db.tables || []).map((t: any) => `${t.table} (${t.rows})`).join(', ') || 'none'}</div>
                    </div>
                  ))}
                </div>
              )}
              {obsTab === 'routes' && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 4, maxHeight: 240, overflowY: 'auto' }}>
                  {obsRoutes.map((rt: any, i: number) => (
                    <div key={i} style={{ padding: 6, background: '#171A1E', borderRadius: 4, fontSize: 11, display: 'flex', justifyContent: 'space-between' }}>
                      <span><b style={{ color: '#38B889' }}>{(rt.methods || []).join(',')}</b> {rt.path}</span>
                      <span style={{ color: '#94A3B8' }}>{rt.name}</span>
                    </div>
                  ))}
                </div>
              )}
              {obsTab === 'system' && obsSys && (
                <pre style={{ margin: 0, padding: 8, background: '#171A1E', borderRadius: 6, fontSize: 11, color: '#F7F2E7', overflowX: 'auto' }}>
                  {JSON.stringify(obsSys, null, 2)}
                </pre>
              )}
            </div>
          )}
          {win.id === 'music' && <MusicStudio authHeaders={authHeaders} ayatSpeaking={ayatState === 'speaking'} />}
          {win.id === 'smarthome' && <SmartHomeCenter authHeaders={authHeaders} />}
          {win.id === 'marketplace' && <ApiMarketplace authHeaders={authHeaders} />}
          {win.id === 'cap_center' && <CapabilityCenter authHeaders={authHeaders} />}
        </FloatingWindow>
      ))}

      <footer className="ayat-taskbar">
        <span style={{ fontSize: 11, fontFamily: 'var(--ayat-font-mono)', fontWeight: 700, color: '#C5A46D', letterSpacing: 1.5 }}>TASKBAR</span>
        {windows.map((w) => (
          <button key={w.id} onClick={() => setWindows((p) => p.map((x) => (x.id === w.id ? { ...x, minimized: false, workspace: w.workspace } : x)))} className={`ayat-btn ${w.minimized ? '' : 'ayat-btn-active'}`} style={{ fontSize: 11, padding: '4px 10px' }}>
            {w.title} (W{w.workspace})
          </button>
        ))}
      </footer>
    </div>
    </AyatMotionRoot>
  )
}

export default App
