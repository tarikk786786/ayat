import React, { useRef, useState } from 'react'
import { Columns, Maximize2, Minimize2, X } from 'lucide-react'

export interface WinState {
  id: string
  title: string
  workspace: number
  x: number
  y: number
  w: number
  h: number
  minimized: boolean
  maximized: boolean
  z: number
}

interface Props {
  win: WinState
  onFocus: (id: string) => void
  onMove: (id: string, x: number, y: number) => void
  onSnap?: (id: string, side: 'left' | 'right') => void
  onToggleMin: (id: string) => void
  onToggleMax: (id: string) => void
  onClose: (id: string) => void
  children: React.ReactNode
}

export const FloatingWindow: React.FC<Props> = ({
  win,
  onFocus,
  onMove,
  onSnap,
  onToggleMin,
  onToggleMax,
  onClose,
  children,
}) => {
  const dragRef = useRef<{ sx: number; sy: number; ox: number; oy: number } | null>(null)
  const [dragging, setDragging] = useState(false)

  if (win.minimized) return null

  const style: React.CSSProperties = win.maximized
    ? { position: 'fixed', top: 232, left: 12, right: 12, bottom: 56, zIndex: win.z }
    : { position: 'fixed', top: Math.max(226, win.y), left: win.x, width: win.w, height: win.h, zIndex: win.z }

  const onPointerDown = (e: React.PointerEvent) => {
    onFocus(win.id)
    if (win.maximized) return
    dragRef.current = { sx: e.clientX, sy: e.clientY, ox: win.x, oy: win.y }
    setDragging(true)
    ;(e.currentTarget as HTMLElement).setPointerCapture(e.pointerId)
  }

  const onPointerMove = (e: React.PointerEvent) => {
    if (!dragging || !dragRef.current) return
    const dx = e.clientX - dragRef.current.sx
    const dy = e.clientY - dragRef.current.sy
    onMove(win.id, Math.max(8, dragRef.current.ox + dx), Math.max(226, dragRef.current.oy + dy))
  }

  const onPointerUp = () => {
    dragRef.current = null
    setDragging(false)
  }

  return (
    <section
      className="ayat-floating-win ayat-glass"
      aria-label={win.title}
      onMouseDown={() => onFocus(win.id)}
      style={{
        ...style,
        borderRadius: 14,
        display: 'flex',
        flexDirection: 'column',
        overflow: 'hidden',
        resize: win.maximized ? 'none' : 'both',
      }}
    >
      <div
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerUp}
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '8px 12px',
          background: '#103B36',
          borderBottom: '1px solid rgba(197,164,109,0.25)',
          cursor: win.maximized ? 'default' : 'grab',
          userSelect: 'none',
        }}
      >
        <span style={{ fontSize: 12, fontWeight: 700, letterSpacing: 1.2, color: '#C5A46D' }}>{win.title}</span>
        <div style={{ display: 'flex', gap: 6, alignItems: 'center' }} onPointerDown={(e) => e.stopPropagation()}>
          {onSnap && (
            <>
              <button
                aria-label={`Snap Left ${win.title}`}
                title="Split Left"
                onClick={() => onSnap(win.id, 'left')}
                style={{ background: 'transparent', border: 'none', color: '#C7C0B0', cursor: 'pointer', fontSize: 10 }}
              >
                <Columns size={12} />
              </button>
              <button
                aria-label={`Snap Right ${win.title}`}
                title="Split Right"
                onClick={() => onSnap(win.id, 'right')}
                style={{ background: 'transparent', border: 'none', color: '#C5A46D', cursor: 'pointer', fontSize: 10, fontWeight: 700 }}
              >
                R
              </button>
            </>
          )}
          <button aria-label={`Minimize ${win.title}`} onClick={() => onToggleMin(win.id)} style={{ background: 'transparent', border: 'none', color: '#F7F2E7', cursor: 'pointer' }}>
            <Minimize2 size={13} />
          </button>
          <button aria-label={`Maximize ${win.title}`} onClick={() => onToggleMax(win.id)} style={{ background: 'transparent', border: 'none', color: '#F7F2E7', cursor: 'pointer' }}>
            <Maximize2 size={13} />
          </button>
          <button aria-label={`Close ${win.title}`} onClick={() => onClose(win.id)} style={{ background: 'transparent', border: 'none', color: '#D9534F', cursor: 'pointer' }}>
            <X size={14} />
          </button>
        </div>
      </div>
      <div style={{ flex: 1, padding: 12, overflow: 'auto' }}>{children}</div>
    </section>
  )
}
