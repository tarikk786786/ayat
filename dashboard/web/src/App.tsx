import React, { useEffect, useState } from 'react'
import { AyatCore3D, AyatGesture, AyatOutfit, AyatState, AyatVisualMode } from './components/AyatCore3D'
import { useVisualExperience } from './visual'
import { FloatingWindow, WinState } from './components/FloatingWindow'
import { MusicStudio } from './components/MusicStudio'
import { SmartHomeCenter } from './components/SmartHomeCenter'
import { ApiMarketplace } from './components/ApiMarketplace'
import { CapabilityCenter } from './components/CapabilityCenter'
import { PerceptionCenter } from './components/PerceptionCenter'
import { PluginCenter } from './components/PluginCenter'
import { VoiceLab } from './components/VoiceLab'
import { ConversationPanel } from './components/ConversationPanel'
import { EvolvePanel } from './components/EvolvePanel'
import { PluginCenterPanel } from './components/PluginCenterPanel'
import { CommandCenter } from './components/CommandCenter'
import { OrganisationOffice } from './components/OrganisationOffice'
import { IntegrationsPanel } from './components/IntegrationsPanel'
import {
  AvatarStudioPanel,
  DesktopManagerPanel,
  IslamicKnowledgePanel,
  PluginsPanel,
  ResearchReportsPanel,
} from './components/OperationalPanels'
import { SupportOrb } from './visual/SupportOrb'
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
  Eye,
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
  BookOpen,
  Building2,
  Link2,
  Monitor,
  Sparkles,
} from 'lucide-react'

type Section =
  | 'core'
  | 'office'
  | 'plugins'
  | 'integrations'
  | 'brain'
  | 'voice'
  | 'avatar'
  | 'memory'
  | 'agents'
  | 'skills'
  | 'discovery'
  | 'evolve'
  | 'mcp'
  | 'browser'
  | 'files'
  | 'desktop'
  | 'islamic'
  | 'research'
  | 'settings'
type AppWinId = 'terminal' | 'news' | 'logs' | 'devices' | 'backend_intel' | 'notifications' | 'music' | 'smarthome' | 'marketplace' | 'cap_center' | 'perception' | 'plugin_center' | 'voice_lab' | 'integrations'

const LAYOUT_KEY = 'ayat_os_windows_v1'

export function App() {
  const [section, setSection] = useState<Section>('core')
  const [workspace, setWorkspace] = useState<number>(1)
  const [workspaceSections, setWorkspaceSections] = useState<Record<number, Section>>({ 1: 'core', 2: 'brain', 3: 'memory' })
  const [ayatState, setAyatState] = useState<AyatState>('idle')
  const [avatarOutfit, setAvatarOutfit] = useState<AyatOutfit>('emerald_gold')
  const [avatarHijab, setAvatarHijab] = useState<boolean>(true)
  const [avatarGesture, setAvatarGesture] = useState<AyatGesture>('salaam')
  const [audioLevel, setAudioLevel] = useState<number>(0)
  const [reducedMotion, setReducedMotion] = useState<boolean>(false)
  const [force2D, setForce2D] = useState<boolean>(false)
  const [health, setHealth] = useState<{ ok: boolean; product?: string; creator?: string } | null>(null)
  const [searchQ, setSearchQ] = useState('')
  const [cmdOpen, setCmdOpen] = useState(false)
  const [theme, setTheme] = useState<'dark' | 'light'>('dark')
  const [token, setToken] = useState(() => sessionStorage.getItem('jarvis_token') || sessionStorage.getItem('ayat_token') || localStorage.getItem('jarvis_token') || '')
  const [pinInput, setPinInput] = useState('')
  const [pinBusy, setPinBusy] = useState(false)

  const clearAuthToken = (msg?: string) => {
    sessionStorage.removeItem('jarvis_token')
    sessionStorage.removeItem('ayat_token')
    localStorage.removeItem('jarvis_token')
    setToken('')
    if (msg) setErrorMsg(msg)
  }

  const persistAuthToken = (tok: string, devTok?: string) => {
    sessionStorage.setItem('jarvis_token', tok)
    sessionStorage.setItem('ayat_token', tok)
    localStorage.setItem('jarvis_token', tok)
    if (devTok) localStorage.setItem('jarvis_device_token', devTok)
    setToken(tok)
  }

  const unlockWithPin = async () => {
    const val = pinInput.trim()
    if (!val || pinBusy) return
    setPinBusy(true)
    setErrorMsg('')
    try {
      const r = await fetch('/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ pin: val }),
      })
      const d = await r.json()
      if (r.ok && d.ok && d.token) {
        persistAuthToken(d.token, d.device_token)
        setPinInput('')
      } else {
        setErrorMsg(d.error || 'Invalid PIN or key')
      }
    } catch {
      setErrorMsg('Connection error while signing in')
    } finally {
      setPinBusy(false)
    }
  }
  const [brainData, setBrainData] = useState<any>(null)
  const [modelsData, setModelsData] = useState<any>(null)
  const [providerTests, setProviderTests] = useState<Record<string, any>>({})
  const [providerModels, setProviderModels] = useState<Record<string, any>>({})
  const [testingProv, setTestingProv] = useState<string>('')
  const [discoveringProv, setDiscoveringProv] = useState<string>('')
  const [skillTests, setSkillTests] = useState<Record<string, any>>({})
  const [policyMode, setPolicyMode] = useState<'strict' | 'balanced' | 'flexible'>('balanced')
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
  const [visualMode, setVisualMode] = useState<AyatVisualMode>('core')
  const [windows, setWindows] = useState<WinState[]>(() => {
    try {
      const saved = localStorage.getItem(LAYOUT_KEY)
      const parsed: WinState[] = saved ? JSON.parse(saved) : []
      return parsed.map((w) => ({
        ...w,
        y: Math.max(232, Number(w.y) || 232),
        z: Math.max(60, Number(w.z) || 60),
      }))
    } catch {
      return []
    }
  })
  const [topZ, setTopZ] = useState(60)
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
      .then((d) => {
        setHealth(d)
        if (d?.dev_auth && !sessionStorage.getItem('jarvis_token') && !localStorage.getItem('jarvis_token')) {
          fetch('/api/dev/session', { method: 'POST', headers: { 'Content-Type': 'application/json' } })
            .then((dr) => (dr.ok ? dr.json() : null))
            .then((dd) => {
              if (dd?.ok && dd?.token) persistAuthToken(dd.token)
            })
            .catch(() => {})
        }
      })
      .catch(() => setHealth({ ok: false }))
  }, [])

  useEffect(() => { vxe.setSessionState(ayatState) }, [ayatState])
  useEffect(() => { vxe.setAudioLevel(audioLevel) }, [audioLevel])
  useEffect(() => { vxe.setReducedMotion(reducedMotion) }, [reducedMotion])
  useEffect(() => { vxe.setForce2D(force2D) }, [force2D])

  // Validate stored bearer token on startup and silently renew via device_token or surface PIN lock on 401
  useEffect(() => {
    let cancelled = false
    const verifyOrRenew = async () => {
      if (!token) {
        const devTok = localStorage.getItem('jarvis_device_token')
        if (!devTok) return
        try {
          const dr = await fetch('/api/device-login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ device_token: devTok }),
          })
          if (dr.ok && !cancelled) {
            const dd = await dr.json()
            if (dd.ok && dd.token) persistAuthToken(dd.token)
          }
        } catch {}
        return
      }
      try {
        const r = await fetch('/api/brain/status', {
          headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
        })
        if (r.status === 401 && !cancelled) {
          const devTok = localStorage.getItem('jarvis_device_token')
          if (devTok) {
            try {
              const dr = await fetch('/api/device-login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ device_token: devTok }),
              })
              if (dr.ok) {
                const dd = await dr.json()
                if (dd.ok && dd.token && !cancelled) {
                  persistAuthToken(dd.token)
                  return
                }
              }
            } catch {}
          }
          clearAuthToken()
        }
      } catch {}
    }
    verifyOrRenew()
    return () => { cancelled = true }
  }, [])

  useEffect(() => {
    try {
      localStorage.setItem(LAYOUT_KEY, JSON.stringify(windows))
    } catch {}
  }, [windows])

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme)
  }, [theme])

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        setCmdOpen((o) => !o)
      }
      if (e.key === 'Escape') setCmdOpen(false)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  const authHeaders = (): HeadersInit =>
    token ? { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' } : { 'Content-Type': 'application/json' }

  const handlePanelError = (msg: string) => {
    if (msg && msg.includes('401')) {
      clearAuthToken('Session expired — enter PIN (786786) above to unlock')
      return
    }
    setErrorMsg(msg)
  }

  useEffect(() => {
    if (!token) return
    if (section === 'brain') loadBrain()
    if (section === 'skills') loadSkills()
  }, [token])

  // Real-time event stream over WebSocket synced with runtime event_bus
  useEffect(() => {
    if (!token || typeof WebSocket === 'undefined') return
    const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const wsUrl = `${proto}//${window.location.host}/ws?token=${encodeURIComponent(token)}`
    let ws: WebSocket | null = null
    let closed = false
    try {
      ws = new WebSocket(wsUrl)
      ws.onmessage = (e) => {
        if (closed) return
        try {
          const msg = JSON.parse(e.data)
          if (msg?.type === 'event' && msg.event) {
            const ev = msg.event
            const norm = {
              id: ev.event_id || ev.id || `${ev.ts}-${ev.topic || 'ev'}`,
              ts: ev.ts || '',
              source: ev.source || 'event_bus',
              component: ev.component || ev.source || 'runtime',
              severity: ev.error ? 'ERROR' : 'INFO',
              status: ev.status || 'RECORDED',
              detail: ev.summary || ev.error || ev.topic || '',
            }
            setLogsData((prev) => [norm, ...prev.filter((x) => x.id !== norm.id)].slice(0, 40))
            const topic = String(ev.topic || '').toLowerCase()
            const st = String(ev.status || '').toUpperCase()
            if (topic.includes('voice.synthesiz') && st === 'COMPLETED') {
              setAyatState('speaking')
            } else if (topic.includes('voice.transcrib') && st === 'STARTED') {
              setAyatState('listening')
            } else if ((topic.includes('brain') || topic.includes('chat')) && st === 'STARTED') {
              setAyatState('thinking')
            } else if (topic.includes('computer_use') || topic.includes('mcp') || topic.includes('task')) {
              if (st === 'STARTED' || st === 'RUNNING') setAyatState('executing')
              else if (st === 'FAILED' || st === 'ERROR' || st === 'BLOCKED') setAyatState('error')
            }
          }
        } catch {}
      }
      ws.onerror = () => {}
    } catch {}
    return () => {
      closed = true
      try {
        ws?.close()
      } catch {}
    }
  }, [token])

  const openWindow = (id: AppWinId, title: string) => {
    const z = topZ + 1
    setTopZ(z)
    setWindows((prev) => {
      const existing = prev.find((w) => w.id === id)
      if (existing) {
        return prev.map((w) => (w.id === id ? { ...w, minimized: false, workspace, y: Math.max(232, w.y), z } : w))
      }
      const slot = prev.filter((w) => w.workspace === workspace && !w.minimized).length % 5
      const vw = typeof window !== 'undefined' ? window.innerWidth : 1280
      const vh = typeof window !== 'undefined' ? window.innerHeight : 800
      const x = Math.max(16, Math.min(vw - 580, 72 + slot * 28))
      const y = Math.max(232, Math.min(vh - 430, 232 + slot * 24))
      return [...prev, { id, title, workspace, x, y, w: 560, h: 400, minimized: false, maximized: false, z }]
    })
    if (id === 'news') loadNews(newsCat)
    if (id === 'logs') loadLogs()
    if (id === 'devices') loadDevices()
    if (id === 'backend_intel') loadObs(obsTab)
    if (id === 'notifications') loadNotifications()
  }

  const snapWindow = (id: string, side: 'left' | 'right') => {
    const halfW = Math.max(320, Math.floor((window.innerWidth - 36) / 2))
    const h = Math.max(300, window.innerHeight - 292)
    const x = side === 'left' ? 12 : halfW + 24
    setWindows((prev) => prev.map((w) => (w.id === id ? { ...w, maximized: false, x, y: 232, w: halfW, h } : w)))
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
      if (r1.status === 401) {
        clearAuthToken('Session expired — enter PIN (786786) above to unlock')
        return
      }
      if (!r1.ok) throw new Error(`HTTP ${r1.status} — sign in via /login or enter PIN above`)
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
      if (r.status === 401) {
        clearAuthToken('Session expired — enter PIN (786786) above to unlock')
        return
      }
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
      if (r.status === 401) {
        clearAuthToken('Session expired — enter PIN (786786) above to unlock')
        setAyatState('error')
        return
      }
      if (!r.ok) throw new Error(`HTTP ${r.status} — authentication required`)
      setDiscoverData(await r.json())
      setAyatState('completed')
    } catch (e: any) {
      setErrorMsg(e.message)
      setAyatState('error')
    }
  }

  const navItems: { id: Section; label: string; icon: React.ReactNode }[] = [
    { id: 'core', label: 'Command Center', icon: <Compass size={14} /> },
    { id: 'office', label: 'AI Office', icon: <Building2 size={14} /> },
    { id: 'plugins', label: 'PLUGINS & INTEGRATIONS', icon: <Plug size={14} /> },
    { id: 'integrations', label: 'Integrations Hub', icon: <Link2 size={14} /> },
    { id: 'brain', label: 'AI Brain', icon: <Brain size={14} /> },
    { id: 'voice', label: 'Voice Studio', icon: <Mic size={14} /> },
    { id: 'avatar', label: 'Avatar Studio', icon: <Sparkles size={14} /> },
    { id: 'memory', label: 'Memory', icon: <Database size={14} /> },
    { id: 'agents', label: 'Agents & Tasks', icon: <Bot size={14} /> },
    { id: 'skills', label: 'Skills & Actions', icon: <Layers size={14} /> },
    { id: 'discovery', label: 'Discover', icon: <Search size={14} /> },
    { id: 'evolve', label: 'Evolve', icon: <Rocket size={14} /> },
    { id: 'mcp', label: 'MCP & Auto', icon: <Plug size={14} /> },
    { id: 'browser', label: 'Browser', icon: <Globe size={14} /> },
    { id: 'files', label: 'Files', icon: <FolderOpen size={14} /> },
    { id: 'desktop', label: 'Desktop', icon: <Monitor size={14} /> },
    { id: 'islamic', label: 'Islamic', icon: <BookOpen size={14} /> },
    { id: 'research', label: 'Research', icon: <Globe size={14} /> },
    { id: 'settings', label: 'Settings', icon: <Settings size={14} /> },
  ]

  return (
    <div className="ayat-shell" data-ayat-state={ayatState} data-ayat-vxe-tier={vxe.quality.tier}>
      <header className="ayat-header">
        <div>
          <h1 className="ayat-brand-title" style={{ margin: 0 }}>AYAT</h1>
          <div className="ayat-brand-sub">YOUR WORLD, UNDERSTOOD. · CREATED BY TARIK ISLAM</div>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
          {[1, 2, 3].map((ws) => (
            <button
              key={ws}
              onClick={() => {
                setWorkspaceSections((prev) => ({ ...prev, [workspace]: section }))
                const targetSec = workspaceSections[ws] || 'core'
                setWorkspace(ws)
                setSection(targetSec)
                if (targetSec === 'brain') loadBrain()
                if (targetSec === 'skills') loadSkills()
              }}
              className={`ayat-btn ${workspace === ws ? 'ayat-btn-active' : ''}`}
              style={{ fontSize: 11, padding: '4px 10px' }}
            >
              Workspace {ws}
            </button>
          ))}
          <button onClick={() => setCmdOpen((o) => !o)} className="ayat-btn" style={{ fontSize: 11, padding: '4px 10px' }} aria-label="Command Palette" title="Command Palette (Ctrl+K)">
            <Search size={12} /> <span aria-hidden="true">Ctrl+K</span>
          </button>
          <button onClick={() => setTheme((t) => (t === 'dark' ? 'light' : 'dark'))} className="ayat-btn" style={{ fontSize: 11, padding: '4px 10px' }} aria-label="Toggle Theme" title={theme === 'dark' ? 'Switch to Light Theme' : 'Switch to Dark Theme'}>
            <span aria-hidden="true">{theme === 'dark' ? 'Light' : 'Dark'}</span>
          </button>
          <span style={{ fontSize: 11, fontFamily: 'var(--ayat-font-mono)', padding: '4px 11px', borderRadius: 99, border: '1px solid rgba(197,164,109,0.35)', background: health?.ok ? 'var(--ayat-jade-soft)' : 'rgba(217,164,65,0.12)', color: health?.ok ? '#38B889' : '#D9A441' }}>
            {health?.ok ? (token ? '● BACKEND CONNECTED' : '○ API ONLINE · AUTH REQUIRED') : '○ BACKEND OFFLINE / PREVIEW'}
          </span>
        </div>
      </header>

      <nav aria-label="AYAT Workspace Navigation" className="ayat-nav-rail">
        <div className="ayat-nav-tier">
          <span className="ayat-tier-label">OS</span>
          {navItems.map((it) => (
            <button
              key={it.id}
              onClick={() => {
                setSection(it.id)
                setWorkspaceSections((prev) => ({ ...prev, [workspace]: it.id }))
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
        <div className="ayat-nav-tier ayat-nav-apps">
          <span className="ayat-tier-label">APPS</span>
          <button onClick={() => openWindow('terminal', 'PowerShell Terminal')} className="ayat-btn ayat-btn-app"><Terminal size={14} /> Terminal</button>
          <button onClick={() => openWindow('news', 'News Center')} className="ayat-btn ayat-btn-app"><Newspaper size={14} /> News</button>
          <button onClick={() => openWindow('logs', 'Logs & Activity Center')} className="ayat-btn ayat-btn-app"><Activity size={14} /> Logs</button>
          <button onClick={() => openWindow('devices', 'Multi-Device Hub')} className="ayat-btn ayat-btn-app"><Smartphone size={14} /> Devices</button>
          <button onClick={() => openWindow('backend_intel', 'Live Monitor & Backend Intel')} className="ayat-btn ayat-btn-app"><Database size={14} /> Live Monitor</button>
          <button onClick={() => openWindow('music', 'AYAT MUSIC STUDIO')} className="ayat-btn ayat-btn-app"><Music size={14} /> Music Studio</button>
          <button onClick={() => openWindow('smarthome', 'AYAT SMART HOME & IoT')} className="ayat-btn ayat-btn-app"><Home size={14} /> Smart Home</button>
          <button onClick={() => openWindow('marketplace', 'AYAT API MARKETPLACE')} className="ayat-btn ayat-btn-app"><Globe size={14} /> API Market</button>
          <button onClick={() => openWindow('cap_center', 'AYAT CAPABILITY CENTER')} className="ayat-btn ayat-btn-app"><Blocks size={14} /> Capabilities</button>
          <button onClick={() => openWindow('perception', 'AYAT PERCEPTION & AWARENESS')} className="ayat-btn ayat-btn-app"><Eye size={14} /> Perception</button>
          <button onClick={() => openWindow('plugin_center', 'AYAT PLUGIN & CONNECTOR CENTER')} className="ayat-btn ayat-btn-app"><Plug size={14} /> Plugins</button>
          <button onClick={() => openWindow('voice_lab', 'AYAT VOICE LABORATORY')} className="ayat-btn ayat-btn-app"><Mic size={14} /> Voice Lab</button>
          <button onClick={() => openWindow('integrations', 'Integrations Gateway')} className="ayat-btn ayat-btn-app"><Link2 size={14} /> Integrations</button>
          <button onClick={() => openWindow('notifications', 'Notifications')} className="ayat-btn ayat-btn-app"><Bell size={14} /> Alerts</button>
        </div>
      </nav>

      {!token && (
        <div role="status" style={{ margin: '10px 20px 0', padding: '10px 14px', borderRadius: 8, background: 'rgba(197,164,109,0.12)', border: '1px solid rgba(197,164,109,0.4)', color: 'var(--ayat-ink)', fontSize: 12, display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 10, flexWrap: 'wrap' }}>
          <span>
            <b style={{ color: 'var(--ayat-gold)' }}>Session locked:</b> Enter PIN (e.g. <code>786786</code>) or sign in via <a href="/login" style={{ color: '#38B889', fontWeight: 700 }}>/login</a>.
          </span>
          <div style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
            <input
              type="password"
              aria-label="Session PIN"
              placeholder="Enter PIN (786786)..."
              value={pinInput}
              onChange={(e) => setPinInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') unlockWithPin()
              }}
              style={{ padding: '4px 8px', borderRadius: 6, border: '1px solid rgba(197,164,109,0.35)', background: 'var(--ayat-surface-solid)', color: 'var(--ayat-ink)', fontSize: 11 }}
            />
            <button onClick={unlockWithPin} disabled={pinBusy} className="ayat-btn ayat-btn-active" style={{ fontSize: 11, padding: '4px 10px' }}>
              {pinBusy ? 'Unlocking...' : 'Unlock'}
            </button>
          </div>
        </div>
      )}

      {errorMsg && (
        <div role="alert" style={{ margin: '10px 20px 0', padding: '8px 12px', borderRadius: 6, background: 'rgba(217,83,79,0.14)', border: '1px solid #D9534F', color: '#F7F2E7', fontSize: 12 }}>
          {errorMsg}
        </div>
      )}

      <main className="ayat-main-grid">
        <section aria-label="Living 3D AI Core" className="ayat-card ayat-glass" style={{ display: 'flex', flexDirection: 'column', minHeight: 440, gap: 10 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <SupportOrb
                state={ayatState === 'speaking' ? 'speaking' : ayatState === 'listening' ? 'listening' : ayatState === 'thinking' ? 'thinking' : 'idle'}
                level={audioLevel}
                size={36}
              />
              <span style={{ fontSize: 12, fontWeight: 700, letterSpacing: 1.5, color: 'var(--ayat-gold)' }}>AYAT 3D · {ayatState.toUpperCase()}</span>
            </div>
            <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap', alignItems: 'center' }}>
              {(['idle', 'listening', 'thinking', 'speaking', 'happy', 'concerned', 'interrupted'] as AyatState[]).map((s) => (
                <button key={s} onClick={() => setAyatState(s)} style={{ fontSize: 10, padding: '3px 7px', borderRadius: 99, border: '1px solid rgba(197,164,109,0.28)', background: ayatState === s ? '#C5A46D' : 'transparent', color: ayatState === s ? '#171A1E' : 'var(--ayat-ink)', cursor: 'pointer', fontWeight: ayatState === s ? 700 : 500 }}>
                  {s}
                </button>
              ))}
            </div>
          </div>
          <div className="ayat-stage">
            <div style={{ flex: 1 }}>
              <AyatCore3D
                state={ayatState}
                mode={visualMode}
                outfit={avatarOutfit}
                hijab={avatarHijab}
                gesture={avatarGesture}
                audioLevel={audioLevel}
                reducedMotion={reducedMotion}
                particleCount={vxe.quality.particleCount}
                force2D={force2D}
                onCoreClick={() => setAyatState((p) => (p === 'idle' ? 'listening' : 'idle'))}
              />
            </div>
            <div className="ayat-stage-dock">
              <button
                onClick={() => setVisualMode((m) => (m === 'core' ? 'avatar' : 'core'))}
                style={{ fontSize: 11, padding: '4px 10px', borderRadius: 99, border: '1px solid rgba(56,184,137,0.5)', background: visualMode === 'avatar' ? '#38B889' : 'transparent', color: visualMode === 'avatar' ? '#171A1E' : '#38B889', fontWeight: 700, cursor: 'pointer' }}
              >
                {visualMode === 'core' ? '3D Avatar' : 'Particle Orb'}
              </button>
              <button
                type="button"
                className="ayat-btn"
                title={`Visual quality: ${vxe.quality.tier} (${vxe.quality.reason})`}
                onClick={() => vxe.setPreferEco(!vxe.preferEco)}
                style={{ fontSize: 10, padding: '4px 9px', borderRadius: 99 }}
              >
                VXE {vxe.preferEco ? 'ECO' : vxe.quality.tier.toUpperCase()}
              </button>
              {visualMode === 'avatar' && (
                <>
                  <button
                    onClick={() => setAvatarHijab((h) => !h)}
                    style={{ fontSize: 11, padding: '4px 10px', borderRadius: 99, border: '1px solid rgba(197,164,109,0.35)', background: avatarHijab ? '#103B36' : 'transparent', color: '#F7F2E7', cursor: 'pointer' }}
                  >
                    {avatarHijab ? 'Hijab: On' : 'Hijab: Off'}
                  </button>
                  <button
                    onClick={() => setAvatarOutfit((o) => (o === 'emerald_gold' ? 'cream_pearl' : o === 'cream_pearl' ? 'royal_olive' : 'emerald_gold'))}
                    style={{ fontSize: 11, padding: '4px 10px', borderRadius: 99, border: '1px solid rgba(197,164,109,0.35)', background: 'transparent', color: '#C5A46D', cursor: 'pointer' }}
                  >
                    Outfit: {avatarOutfit}
                  </button>
                  <button
                    onClick={() => setAvatarGesture((g) => (g === 'salaam' ? 'namaste' : g === 'namaste' ? 'idle' : 'salaam'))}
                    style={{ fontSize: 11, padding: '4px 10px', borderRadius: 99, border: '1px solid rgba(56,184,137,0.35)', background: 'transparent', color: '#38B889', cursor: 'pointer' }}
                  >
                    Gesture: {avatarGesture}
                  </button>
                </>
              )}
            </div>
          </div>
        </section>

        <section aria-label="Workspace Panel" className="ayat-card ayat-glass" style={{ overflowY: 'auto' }}>
          {section === 'core' && (
            <CommandCenter
              hasToken={Boolean(token)}
              authHeaders={authHeaders}
              onError={handlePanelError}
              onOpenSection={(id) => setSection(id as Section)}
              onOpenWindow={openWindow}
              companionState={ayatState}
              companion={
                <AyatCore3D
                  state={ayatState}
                  mode="avatar"
                  outfit={avatarOutfit}
                  hijab={avatarHijab}
                  gesture={avatarGesture}
                  audioLevel={audioLevel}
                  reducedMotion={reducedMotion}
                  particleCount={vxe.quality.particleCount}
                  force2D={force2D}
                  onCoreClick={() => setAyatState((p) => (p === 'idle' ? 'listening' : 'idle'))}
                />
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

          {section === 'office' && (
            <OrganisationOffice
              hasToken={Boolean(token)}
              authHeaders={authHeaders}
              onError={handlePanelError}
            />
          )}

          {section === 'plugins' && (
            <div style={{ display: 'grid', gap: 12 }}>
              <PluginsPanel hasToken={Boolean(token)} authHeaders={authHeaders} onError={handlePanelError} />
              <PluginCenterPanel authHeaders={authHeaders} onError={handlePanelError} />
            </div>
          )}

          {section === 'integrations' && <IntegrationsPanel authHeaders={authHeaders} onError={handlePanelError} />}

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
                  <div style={{ padding: 10, borderRadius: 6, background: '#171A1E', border: '1px solid rgba(197,164,109,0.22)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                    <span style={{ fontSize: 12, fontWeight: 600, color: '#C5A46D' }}>Response Policy Mode</span>
                    <div style={{ display: 'flex', gap: 6 }}>
                      {(['strict', 'balanced', 'flexible'] as const).map((m) => (
                        <button
                          key={m}
                          onClick={async () => {
                            setPolicyMode(m)
                            await fetch('/api/brain/policy', { method: 'POST', headers: authHeaders(), body: JSON.stringify({ policy_mode: m }) })
                          }}
                          style={{ fontSize: 11, padding: '4px 10px', borderRadius: 99, border: '1px solid rgba(197,164,109,0.35)', background: (brainData.policy_mode || policyMode) === m ? '#C5A46D' : 'transparent', color: (brainData.policy_mode || policyMode) === m ? '#171A1E' : '#F7F2E7', fontWeight: 600, cursor: 'pointer', textTransform: 'capitalize' }}
                        >
                          {m}
                        </button>
                      ))}
                    </div>
                  </div>
                  {modelsData?.providers && (
                    <div style={{ display: 'grid', gap: 6, marginTop: 4 }}>
                      <div style={{ fontSize: 11, fontWeight: 700, color: '#C5A46D' }}>Providers &amp; Live Connection Tests</div>
                      {(modelsData.providers || []).map((p: any) => {
                        const tr = providerTests[p.id]
                        const dm = providerModels[p.id]
                        return (
                          <div key={p.id} style={{ padding: 8, borderRadius: 6, background: '#171A1E', border: '1px solid rgba(197,164,109,0.18)', display: 'grid', gap: 4 }}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                              <div style={{ fontSize: 11 }}>
                                <b>{p.name}</b> · <span style={{ color: p.configured ? '#38B889' : '#8E9994' }}>{p.configured ? 'Configured' : 'Unconfigured'}</span>
                                {tr && (
                                  <span style={{ marginLeft: 8, color: tr.ok ? '#38B889' : '#D9534F' }}>
                                    [{tr.status}{tr.latency_ms ? ` · ${tr.latency_ms}ms` : ''}{tr.error ? ` · ${tr.error}` : ''}]
                                  </span>
                                )}
                              </div>
                              <div style={{ display: 'flex', gap: 4 }}>
                                <button
                                  disabled={discoveringProv === p.id}
                                  onClick={async () => {
                                    setDiscoveringProv(p.id)
                                    try {
                                      const r = await fetch('/api/brain/discover', { method: 'POST', headers: authHeaders(), body: JSON.stringify({ provider_id: p.id }) })
                                      if (r.ok) {
                                        const d = await r.json()
                                        setProviderModels((prev) => ({ ...prev, [p.id]: d }))
                                      }
                                    } finally {
                                      setDiscoveringProv('')
                                    }
                                  }}
                                  style={{ fontSize: 10, padding: '4px 8px', borderRadius: 4, border: '1px solid rgba(197,164,109,0.45)', background: 'transparent', color: '#C5A46D', fontWeight: 700, cursor: 'pointer' }}
                                >
                                  {discoveringProv === p.id ? 'Scanning...' : 'Discover Models'}
                                </button>
                                <button
                                  disabled={testingProv === p.id}
                                  onClick={async () => {
                                    setTestingProv(p.id)
                                    try {
                                      const r = await fetch('/api/brain/test', { method: 'POST', headers: authHeaders(), body: JSON.stringify({ provider_id: p.id }) })
                                      if (r.ok) {
                                        const d = await r.json()
                                        setProviderTests((prev) => ({ ...prev, [p.id]: d }))
                                      }
                                    } finally {
                                      setTestingProv('')
                                    }
                                  }}
                                  style={{ fontSize: 10, padding: '4px 9px', borderRadius: 4, border: '1px solid rgba(56,184,137,0.45)', background: 'transparent', color: '#38B889', fontWeight: 700, cursor: 'pointer' }}
                                >
                                  {testingProv === p.id ? 'Testing...' : 'Test Connection'}
                                </button>
                              </div>
                            </div>
                            {dm && (
                              <div style={{ fontSize: 10, color: dm.ok ? '#A6B4AE' : '#D9534F' }}>
                                {dm.ok ? `Discovered (${dm.models?.length || 0}): ${(dm.models || []).slice(0, 6).map((m: any) => m.id).join(', ')}` : `Discovery ${dm.status}: ${dm.error || 'unavailable'}`}
                              </div>
                            )}
                          </div>
                        )
                      })}
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {section === 'voice' && (
            <VoiceStudioPanel
              authHeaders={authHeaders}
              onError={handlePanelError}
              preferredVoice={preferredVoice}
              setPreferredVoice={setPreferredVoice}
              voiceStyle={voiceStyle}
              setVoiceStyle={setVoiceStyle}
              voiceSpeed={voiceSpeed}
              setVoiceSpeed={setVoiceSpeed}
            />
          )}

          {section === 'memory' && <MemoryExplorerPanel authHeaders={authHeaders} onError={handlePanelError} />}
          {section === 'agents' && <AgentsTasksPanel authHeaders={authHeaders} onError={handlePanelError} />}
          {section === 'evolve' && <EvolvePanel authHeaders={authHeaders} onError={handlePanelError} />}
          {section === 'mcp' && <McpAutomationsPanel authHeaders={authHeaders} onError={handlePanelError} />}
          {section === 'files' && <FileManagerPanel authHeaders={authHeaders} onError={handlePanelError} />}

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
                  {(skillsData.skills || []).map((s: any) => {
                    const slug = s.slug || s.name
                    const st = skillTests[slug]
                    return (
                      <div key={s.name} style={{ padding: 10, borderRadius: 6, background: '#171A1E', border: '1px solid rgba(197,164,109,0.2)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
                        <div>
                          <div style={{ fontWeight: 600, fontSize: 13 }}>
                            {s.name} <span style={{ color: '#38B889', fontSize: 11 }}>({s.status})</span>
                            {st && <span style={{ marginLeft: 8, fontSize: 10, color: st.ok ? '#38B889' : '#D9A441' }}>[{st.status || (st.ok ? 'SMOKE_PASSED' : 'FAILED')}]</span>}
                          </div>
                          <div style={{ fontSize: 11, color: '#8E9994' }}>{s.purpose}</div>
                        </div>
                        <button
                          onClick={async () => {
                            const r = await fetch(`/api/skills/${encodeURIComponent(slug)}/test`, { method: 'POST', headers: authHeaders() })
                            if (r.ok) {
                              const d = await r.json()
                              setSkillTests((prev) => ({ ...prev, [slug]: d }))
                            }
                          }}
                          style={{ fontSize: 10, padding: '4px 8px', borderRadius: 4, border: '1px solid rgba(56,184,137,0.45)', background: 'transparent', color: '#38B889', fontWeight: 700, cursor: 'pointer' }}
                        >
                          Smoke Test
                        </button>
                      </div>
                    )
                  })}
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

          {section === 'avatar' && (
            <AvatarStudioPanel
              state={ayatState}
              setState={setAyatState}
              outfit={avatarOutfit}
              setOutfit={setAvatarOutfit}
              hijab={avatarHijab}
              setHijab={setAvatarHijab}
              gesture={avatarGesture}
              setGesture={setAvatarGesture}
              visualMode={visualMode}
              setVisualMode={setVisualMode}
              audioLevel={audioLevel}
              reducedMotion={reducedMotion}
              force2D={force2D}
            />
          )}

          {section === 'desktop' && (
            <DesktopManagerPanel hasToken={Boolean(token)} authHeaders={authHeaders} onError={handlePanelError} />
          )}

          {section === 'browser' && (
            <DesktopManagerPanel hasToken={Boolean(token)} authHeaders={authHeaders} onError={handlePanelError} />
          )}

          {section === 'islamic' && (
            <IslamicKnowledgePanel hasToken={Boolean(token)} authHeaders={authHeaders} onError={handlePanelError} />
          )}

          {section === 'research' && (
            <ResearchReportsPanel hasToken={Boolean(token)} authHeaders={authHeaders} onError={handlePanelError} />
          )}

          {section === 'settings' && (
            <SecurityBackupPanel
              authHeaders={authHeaders}
              onError={handlePanelError}
              token={token}
              setToken={setToken}
              reducedMotion={reducedMotion}
              setReducedMotion={setReducedMotion}
              force2D={force2D}
              setForce2D={setForce2D}
              onResetLayout={() => setWindows([])}
            />
          )}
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
          {win.id === 'perception' && <PerceptionCenter authHeaders={authHeaders} />}
          {win.id === 'plugin_center' && <PluginCenter authHeaders={authHeaders} />}
          {win.id === 'voice_lab' && <VoiceLab authHeaders={authHeaders} />}
          {win.id === 'integrations' && <IntegrationsPanel authHeaders={authHeaders} onError={handlePanelError} />}
        </FloatingWindow>
      ))}

      {cmdOpen && (
        <div role="dialog" aria-label="Global Command Palette" style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.55)', zIndex: 1200, display: 'flex', alignItems: 'flex-start', justifyContent: 'center', paddingTop: 90 }} onClick={() => setCmdOpen(false)}>
          <div className="ayat-glass" style={{ width: 'min(520px, 92vw)', borderRadius: 12, padding: 14, display: 'grid', gap: 8 }} onClick={(e) => e.stopPropagation()}>
            <input
              autoFocus
              value={searchQ}
              onChange={(e) => setSearchQ(e.target.value)}
              placeholder="Jump to workspace or launch window..."
              style={{ padding: 8, background: '#171A1E', color: '#F7F2E7', border: '1px solid #C5A46D', borderRadius: 6, fontSize: 13 }}
            />
            <div style={{ display: 'grid', gap: 4, maxHeight: 240, overflowY: 'auto' }}>
              {([
                ['terminal', 'PowerShell Terminal'],
                ['voice_lab', 'AYAT VOICE LABORATORY'],
                ['music', 'AYAT MUSIC STUDIO'],
                ['smarthome', 'AYAT SMART HOME & IoT'],
                ['perception', 'AYAT PERCEPTION & AWARENESS'],
                ['plugin_center', 'AYAT PLUGIN & CONNECTOR CENTER'],
                ['backend_intel', 'Live Monitor & Backend Intel'],
              ] as const)
                .filter(([, lbl]) => !searchQ.trim() || lbl.toLowerCase().includes(searchQ.toLowerCase()))
                .map(([id, lbl]) => (
                  <button key={id} onClick={() => { openWindow(id, lbl); setCmdOpen(false) }} className="ayat-btn" style={{ justifyContent: 'flex-start' }}>
                    {lbl}
                  </button>
                ))}
            </div>
          </div>
        </div>
      )}

      <footer className="ayat-taskbar">
        <span style={{ fontSize: 11, fontFamily: 'var(--ayat-font-mono)', fontWeight: 700, color: '#C5A46D', letterSpacing: 1.5 }}>TASKBAR</span>
        {windows.map((w) => (
          <button key={w.id} onClick={() => setWindows((p) => p.map((x) => (x.id === w.id ? { ...x, minimized: false, workspace: w.workspace } : x)))} className={`ayat-btn ${w.minimized ? '' : 'ayat-btn-active'}`} style={{ fontSize: 11, padding: '4px 10px' }}>
            {w.title} (W{w.workspace})
          </button>
        ))}
      </footer>
    </div>
  )
}

export default App
