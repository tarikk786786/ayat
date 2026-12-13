// state/store.ts — Persistent Command Center State (Workspaces, Theme, Shortcuts, Sessions)

export type ThemeMode = 'dark' | 'light'

export interface ManagedWindow {
  id: string
  moduleId: string
  title: string
  workspace: number
  x: number
  y: number
  w: number
  h: number
  minimized: boolean
  maximized: boolean
  alwaysOnTop: boolean
  z: number
}

export interface ShortcutItem {
  id: string
  label: string
  moduleId: string
  command?: string
}

export interface CommandCenterState {
  theme: ThemeMode
  backendUrl: string
  token: string
  workspace: number
  windows: ManagedWindow[]
  shortcuts: ShortcutItem[]
  startupAutoConnect: boolean
  minimizeToTray: boolean
}

const STORAGE_KEY = 'ayat_command_center_state_v1'

export const DEFAULT_SHORTCUTS: ShortcutItem[] = [
  { id: 'sc_plugins', label: 'PLUGINS & INTEGRATIONS', moduleId: 'plugins' },
  { id: 'sc_chat', label: 'Talk to AYAT', moduleId: 'ai_command' },
  { id: 'sc_intel', label: 'Intelligence Brain', moduleId: 'intelligence' },
  { id: 'sc_term', label: 'Open Terminal', moduleId: 'terminal' },
  { id: 'sc_code', label: 'Code Studio', moduleId: 'file_code' },
  { id: 'sc_agents', label: 'Agent Monitor', moduleId: 'agents' },
  { id: 'sc_logs', label: 'Live Logs', moduleId: 'observability' },
  { id: 'sc_auto', label: 'Automation Studio', moduleId: 'automation' },
]

export function loadState(): CommandCenterState {
  const fallbackToken =
    typeof sessionStorage !== 'undefined'
      ? sessionStorage.getItem('ayat_token') || sessionStorage.getItem('jarvis_token') || ''
      : ''
  const defaults: CommandCenterState = {
    theme: 'dark',
    backendUrl: '',
    token: fallbackToken,
    workspace: 1,
    windows: [],
    shortcuts: DEFAULT_SHORTCUTS,
    startupAutoConnect: true,
    minimizeToTray: true,
  }
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return defaults
    const parsed = JSON.parse(raw)
    return {
      ...defaults,
      ...parsed,
      token: parsed.token || fallbackToken,
      shortcuts: Array.isArray(parsed.shortcuts) && parsed.shortcuts.length ? parsed.shortcuts : DEFAULT_SHORTCUTS,
    }
  } catch {
    return defaults
  }
}

export function saveState(state: CommandCenterState): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state))
  } catch {}
}
