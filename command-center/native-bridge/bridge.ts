// native-bridge/bridge.ts — Dual-mode Tauri 2 Rust & Browser Bridge

export interface NativeSystemInfo {
  os_name: string
  os_version: string
  host_name: string
  cpu_count: number
  total_memory_mb: number
  used_memory_mb: number
}

export interface ShellStatus {
  id: string
  name: string
  installed: boolean
}

export function isTauriRuntime(): boolean {
  return typeof window !== 'undefined' && '__TAURI_INTERNALS__' in window
}

export async function getNativeSystemInfo(): Promise<NativeSystemInfo | null> {
  if (!isTauriRuntime()) return null
  try {
    const { invoke } = await import('@tauri-apps/api/core')
    return await invoke<NativeSystemInfo>('get_native_system_info')
  } catch {
    return null
  }
}

export async function checkInstalledShells(): Promise<ShellStatus[] | null> {
  if (!isTauriRuntime()) return null
  try {
    const { invoke } = await import('@tauri-apps/api/core')
    return await invoke<ShellStatus[]>('check_installed_shells')
  } catch {
    return null
  }
}

export async function setAlwaysOnTop(onTop: boolean): Promise<boolean> {
  if (!isTauriRuntime()) return false
  try {
    const { invoke } = await import('@tauri-apps/api/core')
    await invoke('set_window_always_on_top', { onTop })
    return true
  } catch {
    return false
  }
}
