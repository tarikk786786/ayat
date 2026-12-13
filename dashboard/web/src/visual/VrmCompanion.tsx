import React, { useEffect } from 'react'
import type { AyatState } from '../components/AyatCore3D'

export const DEFAULT_VRM_URL = '/os/avatars/ayat.vrm'

type Props = {
  url?: string
  state: AyatState
  audioLevel: number
  reducedMotion: boolean
  onLoadState?: (s: 'loading' | 'ready' | 'missing' | 'error') => void
}

/**
 * Optional VRM companion slot.
 * Checks whether `/os/avatars/ayat.vrm` exists at runtime without requiring `@pixiv/three-vrm`
 * in the base bundle; falls back to `null` when missing so procedural R3F/SVG avatar remains default.
 */
export const VrmCompanion: React.FC<Props> = ({ url, onLoadState }) => {
  useEffect(() => {
    let active = true
    const target = url || DEFAULT_VRM_URL
    fetch(target, { method: 'HEAD' })
      .then((res) => {
        if (!active) return
        onLoadState?.(res.ok ? 'ready' : 'missing')
      })
      .catch(() => {
        if (active) onLoadState?.('missing')
      })
    return () => {
      active = false
    }
  }, [url, onLoadState])

  return null
}
