import React, { useEffect, useRef } from 'react'
import type { VisualSessionState } from './tokens'
import { AyatColor, STATE_ACCENT } from './tokens'

/**
 * Compact audio-reactive support orb (VoiceOrbs / Blob patterns adapted).
 * Emerald–champagne only. Never the whole workspace — companion support chrome.
 */
export type OrbLifecycle =
  | 'idle'
  | 'connecting'
  | 'listening'
  | 'thinking'
  | 'speaking'
  | 'error'
  | 'disabled'

function mapSession(state: VisualSessionState | string): OrbLifecycle {
  switch (state) {
    case 'listening':
      return 'listening'
    case 'thinking':
    case 'responding':
    case 'executing':
      return 'thinking'
    case 'speaking':
      return 'speaking'
    case 'error':
      return 'error'
    case 'interrupted':
      return 'connecting'
    default:
      return 'idle'
  }
}

interface Props {
  state: VisualSessionState | string
  level?: number
  size?: number
  label?: string
  className?: string
}

export const SupportOrb: React.FC<Props> = ({
  state,
  level = 0,
  size = 72,
  label = 'AYAT voice',
  className,
}) => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null)
  const levelRef = useRef(level)
  const life = mapSession(state)
  levelRef.current = Math.max(0, Math.min(1, level))

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return
    let raf = 0
    let t0 = performance.now()
    const dpr = Math.min(2, window.devicePixelRatio || 1)
    canvas.width = size * dpr
    canvas.height = size * dpr
    ctx.scale(dpr, dpr)

    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches

    const draw = (now: number) => {
      const t = (now - t0) / 1000
      const amp = levelRef.current
      const accent = STATE_ACCENT[(state as VisualSessionState)] || AyatColor.gold
      ctx.clearRect(0, 0, size, size)
      const cx = size / 2
      const cy = size / 2

      // Outer halo
      const breath = reduced ? 0 : Math.sin(t * (life === 'thinking' ? 4.2 : 2.2)) * 0.04
      const r = size * (0.28 + breath + amp * 0.08)
      const g = ctx.createRadialGradient(cx, cy, r * 0.2, cx, cy, r * 1.8)
      g.addColorStop(0, accent + 'cc')
      g.addColorStop(0.45, AyatColor.emerald + '99')
      g.addColorStop(1, 'rgba(8,20,18,0)')
      ctx.fillStyle = g
      ctx.beginPath()
      ctx.arc(cx, cy, r * 1.75, 0, Math.PI * 2)
      ctx.fill()

      // Organic rim (blob-ish)
      ctx.beginPath()
      const n = 28
      for (let i = 0; i <= n; i++) {
        const a = (i / n) * Math.PI * 2
        const wobble =
          reduced
            ? 0
            : Math.sin(a * 3 + t * (life === 'speaking' ? 6 : 2.5)) * (2.2 + amp * 6) +
              Math.cos(a * 5 - t * 1.7) * (1.2 + amp * 3)
        const rr = r + wobble
        const x = cx + Math.cos(a) * rr
        const y = cy + Math.sin(a) * rr
        if (i === 0) ctx.moveTo(x, y)
        else ctx.lineTo(x, y)
      }
      ctx.closePath()
      const fill = ctx.createRadialGradient(cx - r * 0.2, cy - r * 0.25, 2, cx, cy, r * 1.2)
      fill.addColorStop(0, '#F7F2E7')
      fill.addColorStop(0.35, accent)
      fill.addColorStop(1, AyatColor.emeraldDeep)
      ctx.fillStyle = fill
      ctx.fill()

      // Listening rings
      if (life === 'listening' && !reduced) {
        for (let k = 0; k < 2; k++) {
          const p = (t * 0.7 + k * 0.5) % 1
          ctx.beginPath()
          ctx.arc(cx, cy, r * (1.2 + p * 0.9), 0, Math.PI * 2)
          ctx.strokeStyle = `rgba(56,184,137,${(1 - p) * 0.45})`
          ctx.lineWidth = 1.5
          ctx.stroke()
        }
      }

      if (!reduced) raf = requestAnimationFrame(draw)
    }

    raf = requestAnimationFrame(draw)
    return () => cancelAnimationFrame(raf)
  }, [size, life, state])

  return (
    <div
      className={className}
      role="img"
      aria-label={`${label}: ${life}`}
      style={{
        width: size,
        height: size,
        borderRadius: '50%',
        position: 'relative',
        flexShrink: 0,
      }}
    >
      <canvas
        ref={canvasRef}
        style={{ width: size, height: size, display: 'block' }}
        width={size}
        height={size}
      />
      <span
        style={{
          position: 'absolute',
          left: '50%',
          bottom: -2,
          transform: 'translateX(-50%)',
          fontSize: 9,
          letterSpacing: '0.08em',
          textTransform: 'uppercase',
          color: '#9DB5AE',
          whiteSpace: 'nowrap',
        }}
      >
        {life}
      </span>
    </div>
  )
}
