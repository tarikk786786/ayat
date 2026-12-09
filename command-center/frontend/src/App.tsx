import React, { useEffect, useMemo, useState } from 'react'
import {
  Activity,
  Bot,
  Brain,
  Command,
  Cpu,
  Database,
  FileCode,
  Home,
  Layers,
  Mic,
  Moon,
  Plug,
  Shield,
  Sparkles,
  Sun,
  Terminal,
  Workflow,
} from 'lucide-react'
import { AyatClient } from '../../services/ayatClient'
import { CommandCenterState, loadState, ManagedWindow, saveState } from '../../state/store'
import { isTauriRuntime, setAlwaysOnTop } from '../../native-bridge/bridge'
import { CommandPalette, PaletteCommand } from '../../components/CommandPalette'
import { WindowManagerFrame } from '../../components/WindowManager'
import { CommandHome } from '../../modules/CommandHome'
import { AiCommandWindow } from '../../modules/AiCommandWindow'
import { TerminalCenter } from '../../modules/TerminalCenter'
import { FileCodeCenter } from '../../modules/FileCodeCenter'
import { AgentControlCenter } from '../../modules/AgentControlCenter'
import { PluginCenterModule } from '../../modules/PluginCenterModule'
import { IntelligenceCenterModule } from '../../modules/IntelligenceCenterModule'
import { DeviceControl } from '../../modules/DeviceControl'
import { VoiceVisionCenter } from '../../modules/VoiceVisionCenter'
import { ObservabilityCenter } from '../../modules/ObservabilityCenter'
import { AutomationStudio } from '../../modules/AutomationStudio'
import { MemoryKnowledge } from '../../modules/MemoryKnowledge'
import { SecuritySystemCenter } from '../../modules/SecuritySystemCenter'

const NAV_ITEMS = [
  { id: 'home', label: 'Command Home', icon: Home },
  { id: 'ai_command', label: 'AI Command', icon: Sparkles },
  { id: 'intelligence', label: 'Intelligence Brain', icon: Brain },
  { id: 'plugins', label: 'PLUGINS & INTEGRATIONS', icon: Plug },
  { id: 'terminal', label: 'Terminal Center', icon: Terminal },
  { id: 'file_code', label: 'File & Code Studio', icon: FileCode },
  { id: 'agents', label: 'Agent Control', icon: Bot },
  { id: 'devices', label: 'Device Control', icon: Cpu },
  { id: 'voice_vision', label: 'Voice & Vision', icon: Mic },
  { id: 'observability', label: 'Live Observability', icon: Activity },
  { id: 'automation', label: 'Automation Studio', icon: Workflow },
  { id: 'memory', label: 'Memory & Knowledge', icon: Database },
  { id: 'security', label: 'Security & System', icon: Shield },
] as const

type ModuleId = (typeof NAV_ITEMS)[number]['id']

export function App() {
  const [state, setState] = useState<CommandCenterState>(() => loadState())
  const [activeModule, setActiveModule] = useState<ModuleId>('home')
  const [paletteOpen, setPaletteOpen] = useState(false)
  const [errorMsg, setErrorMsg] = useState('')
  const [aiPrompt, setAiPrompt] = useState('')
  const [topZ, setTopZ] = useState(30)

  const client = useMemo(() => new AyatClient(state.backendUrl, state.token), [state.backendUrl, state.token])

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', state.theme)
    saveState(state)
  }, [state])

  // Global keyboard shortcuts: Ctrl+K, Ctrl+Shift+Space, Ctrl+Shift+T, Ctrl+Shift+L, Escape
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.ctrlKey && !e.shiftKey && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        setPaletteOpen((v) => !v)
      } else if (e.ctrlKey && e.shiftKey && e.code === 'Space') {
        e.preventDefault()
        setActiveModule('ai_command')
      } else if (e.ctrlKey && e.shiftKey && e.key.toLowerCase() === 't') {
        e.preventDefault()
        openWindow('terminal', 'Terminal Center')
      } else if (e.ctrlKey && e.shiftKey && e.key.toLowerCase() === 'l') {
        e.preventDefault()
        openWindow('observability', 'Live Observability')
      } else if (e.key === 'Escape') {
        setPaletteOpen(false)
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [state.workspace])

  const openWindow = (moduleId: ModuleId, title: string) => {
    const z = topZ + 1
    setTopZ(z)
    setState((prev) => {
      const existing = prev.windows.find((w) => w.moduleId === moduleId && w.workspace === prev.workspace)
      if (existing) {
        return {
          ...prev,
          windows: prev.windows.map((w) => (w.id === existing.id ? { ...w, minimized: false, z } : w)),
        }
      }
      const offset = prev.windows.length * 24
      const win: ManagedWindow = {
        id: `win_${moduleId}_${Date.now()}`,
        moduleId,
        title,
        workspace: prev.workspace,
        x: 240 + offset,
        y: 84 + offset,
        w: 760,
        h: 500,
        minimized: false,
        maximized: false,
        alwaysOnTop: false,
        z,
      }
      return { ...prev, windows: [...prev.windows, win] }
    })
  }

  const renderModule = (modId: ModuleId) => {
    switch (modId) {
      case 'home':
        return <CommandHome client={client} shortcuts={state.shortcuts} onOpenModule={(m) => setActiveModule(m as ModuleId)} onError={setErrorMsg} />
      case 'ai_command':
        return <AiCommandWindow client={client} initialPrompt={aiPrompt} onError={setErrorMsg} />
      case 'terminal':
        return <TerminalCenter client={client} onError={setErrorMsg} />
      case 'file_code':
        return <FileCodeCenter client={client} theme={state.theme} onError={setErrorMsg} />
      case 'agents':
        return <AgentControlCenter client={client} onError={setErrorMsg} />
      case 'intelligence':
        return <IntelligenceCenterModule client={client} onError={setErrorMsg} />
      case 'plugins':
        return <PluginCenterModule client={client} onError={setErrorMsg} />
      case 'devices':
        return <DeviceControl client={client} onError={setErrorMsg} />
      case 'voice_vision':
        return <VoiceVisionCenter client={client} onError={setErrorMsg} />
      case 'observability':
        return <ObservabilityCenter client={client} onError={setErrorMsg} />
      case 'automation':
        return <AutomationStudio client={client} onError={setErrorMsg} />
      case 'memory':
        return <MemoryKnowledge client={client} onError={setErrorMsg} />
      case 'security':
        return (
          <SecuritySystemCenter
            client={client}
            backendUrl={state.backendUrl}
            token={state.token}
            theme={state.theme}
            minimizeToTray={state.minimizeToTray}
            onSaveConfig={(url, tok) => {
              if (typeof sessionStorage !== 'undefined') sessionStorage.setItem('ayat_token', tok)
              setState((p) => ({ ...p, backendUrl: url, token: tok }))
            }}
            onToggleTheme={() => setState((p) => ({ ...p, theme: p.theme === 'dark' ? 'light' : 'dark' }))}
            onToggleTray={() => setState((p) => ({ ...p, minimizeToTray: !p.minimizeToTray }))}
            onResetWindows={() => setState((p) => ({ ...p, windows: [] }))}
            onError={setErrorMsg}
          />
        )
    }
  }

  const paletteCommands: PaletteCommand[] = NAV_ITEMS.map((item) => ({
    id: `nav_${item.id}`,
    title: `Open ${item.label}`,
    category: 'Navigation',
    hint: `Switch main view or pop out ${item.label}`,
    action: () => setActiveModule(item.id),
  })).concat(
    NAV_ITEMS.map((item) => ({
      id: `win_${item.id}`,
      title: `Pop-out Window: ${item.label}`,
      category: 'Window Manager',
      hint: `Open floating window in Workspace ${state.workspace}`,
      action: () => openWindow(item.id, item.label),
    }))
  )

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column', background: 'var(--cc-bg)', color: 'var(--cc-text)', paddingBottom: 42 }}>
      {/* Top Bar */}
      <header style={{ height: 54, padding: '0 16px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', background: 'var(--cc-surface)', borderBottom: '1px solid var(--cc-border)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <span style={{ fontWeight: 800, letterSpacing: 3, color: 'var(--cc-gold)', fontSize: 15 }}>AYAT COMMAND CENTER</span>
          <span style={{ fontSize: 10, padding: '2px 8px', borderRadius: 99, border: '1px solid var(--cc-border)', color: '#38B889' }}>
            {isTauriRuntime() ? 'TAURI 2 NATIVE' : 'DESKTOP WEB'}
          </span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <button onClick={() => setPaletteOpen(true)} style={{ padding: '5px 11px', borderRadius: 8, border: '1px solid var(--cc-border)', background: 'var(--cc-bg)', color: 'var(--cc-text)', fontSize: 12, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 6 }}>
            <Command size={13} color="var(--cc-gold)" /> Command Palette (Ctrl+K)
          </button>
          {[1, 2, 3].map((ws) => (
            <button key={ws} onClick={() => setState((p) => ({ ...p, workspace: ws }))} style={{ padding: '4px 9px', borderRadius: 6, border: '1px solid var(--cc-border)', background: state.workspace === ws ? 'var(--cc-gold)' : 'transparent', color: state.workspace === ws ? '#171A1E' : 'var(--cc-text)', fontSize: 11, fontWeight: 700, cursor: 'pointer' }}>
              W{ws}
            </button>
          ))}
          <button aria-label="Toggle Theme" onClick={() => setState((p) => ({ ...p, theme: p.theme === 'dark' ? 'light' : 'dark' }))} style={{ padding: 6, borderRadius: 6, border: '1px solid var(--cc-border)', background: 'transparent', color: 'var(--cc-text)', cursor: 'pointer' }}>
            {state.theme === 'dark' ? <Sun size={14} /> : <Moon size={14} />}
          </button>
        </div>
      </header>

      <div style={{ flex: 1, display: 'grid', gridTemplateColumns: '214px 1fr' }}>
        {/* Left Navigation Rail */}
        <aside aria-label="Command Center Navigation" style={{ background: 'var(--cc-surface)', borderRight: '1px solid var(--cc-border)', padding: 10, display: 'flex', flexDirection: 'column', gap: 4 }}>
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon
            const active = activeModule === item.id
            return (
              <div key={item.id} style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                <button
                  onClick={() => setActiveModule(item.id)}
                  style={{
                    flex: 1,
                    display: 'flex',
                    alignItems: 'center',
                    gap: 8,
                    padding: '8px 10px',
                    borderRadius: 8,
                    border: 'none',
                    background: active ? 'var(--cc-emerald)' : 'transparent',
                    color: active ? '#F7F2E7' : 'var(--cc-text)',
                    fontSize: 12,
                    fontWeight: active ? 700 : 500,
                    cursor: 'pointer',
                    textAlign: 'left',
                  }}
                >
                  <Icon size={14} color={active ? '#C5A46D' : 'var(--cc-muted)'} />
                  {item.label}
                </button>
                <button
                  title={`Open ${item.label} in floating window`}
                  onClick={() => openWindow(item.id, item.label)}
                  style={{ padding: '4px 6px', borderRadius: 5, border: 'none', background: 'transparent', color: 'var(--cc-muted)', cursor: 'pointer', fontSize: 11 }}
                >
                  +
                </button>
              </div>
            )
          })}
        </aside>

        {/* Main Workspace Canvas */}
        <main style={{ padding: 18, overflowY: 'auto' }}>
          {errorMsg && (
            <div role="alert" style={{ marginBottom: 12, padding: '8px 12px', borderRadius: 8, background: 'rgba(217,83,79,0.14)', border: '1px solid #D9534F', fontSize: 12 }}>
              {errorMsg}
            </div>
          )}
          {renderModule(activeModule)}
        </main>
      </div>

      {/* Floating Multi-Window Layer */}
      {state.windows
        .filter((w) => w.workspace === state.workspace)
        .map((win) => (
          <WindowManagerFrame
            key={win.id}
            win={win}
            onFocus={(id) => {
              const z = topZ + 1
              setTopZ(z)
              setState((p) => ({ ...p, windows: p.windows.map((w) => (w.id === id ? { ...w, z } : w)) }))
            }}
            onMove={(id, x, y) => setState((p) => ({ ...p, windows: p.windows.map((w) => (w.id === id ? { ...w, x, y } : w)) }))}
            onSnap={(id, side) => {
              const half = Math.max(340, Math.floor((window.innerWidth - 250) / 2))
              const x = side === 'left' ? 226 : 226 + half + 10
              setState((p) => ({
                ...p,
                windows: p.windows.map((w) => (w.id === id ? { ...w, maximized: false, x, y: 66, w: half, h: window.innerHeight - 130 } : w)),
              }))
            }}
            onToggleMin={(id) => setState((p) => ({ ...p, windows: p.windows.map((w) => (w.id === id ? { ...w, minimized: !w.minimized } : w)) }))}
            onToggleMax={(id) => setState((p) => ({ ...p, windows: p.windows.map((w) => (w.id === id ? { ...w, maximized: !w.maximized } : w)) }))}
            onTogglePin={(id) => {
              const next = !win.alwaysOnTop
              setAlwaysOnTop(next)
              setState((p) => ({ ...p, windows: p.windows.map((w) => (w.id === id ? { ...w, alwaysOnTop: next } : w)) }))
            }}
            onClose={(id) => setState((p) => ({ ...p, windows: p.windows.filter((w) => w.id !== id) }))}
          >
            {renderModule(win.moduleId as ModuleId)}
          </WindowManagerFrame>
        ))}

      {/* Taskbar */}
      <footer style={{ position: 'fixed', bottom: 0, left: 0, right: 0, height: 38, background: 'var(--cc-emerald)', borderTop: '1px solid var(--cc-border)', display: 'flex', alignItems: 'center', gap: 8, padding: '0 14px', zIndex: 1500 }}>
        <span style={{ fontSize: 11, fontWeight: 700, color: '#C5A46D' }}>WINDOWS</span>
        {state.windows.map((w) => (
          <button
            key={w.id}
            onClick={() => setState((p) => ({ ...p, workspace: w.workspace, windows: p.windows.map((x) => (x.id === w.id ? { ...x, minimized: false } : x)) }))}
            style={{ fontSize: 11, padding: '3px 9px', borderRadius: 4, border: '1px solid rgba(197,164,109,0.4)', background: w.minimized ? '#171A1E' : '#C5A46D', color: w.minimized ? '#F7F2E7' : '#171A1E', fontWeight: 600, cursor: 'pointer' }}
          >
            {w.title} (W{w.workspace})
          </button>
        ))}
      </footer>

      <CommandPalette
        open={paletteOpen}
        onClose={() => setPaletteOpen(false)}
        commands={paletteCommands}
        onNaturalLanguage={(q) => {
          setAiPrompt(q)
          setActiveModule('ai_command')
        }}
      />
    </div>
  )
}

export default App
