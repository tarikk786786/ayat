import React, { useRef, useState } from 'react'
import { Columns, Maximize2, Minimize2, Pin, X } from 'lucide-react'
import { ManagedWindow } from '../state/store'

interface Props {
  win: ManagedWindow
  onFocus: (id: string) => void
  onMove: (id: string, x: number, y: number) => void
  onSnap: (id: string, side: 'left' | 'right') => void
  onToggleMin: (id: string) => void
  onToggleMax: (id: string) => void
  onTogglePin: (id: string) => void
  onClose: (id: string) => void
  children: React.ReactNode
}

export const WindowManagerFrame: React.FC<Props> = ({
  win,
  onFocus,
  onMove,
  onSnap,
  onToggleMin,
  onToggleMax,
  onTogglePin,
  onClose,
  children,
}) => {
  const dragRef = useRef<{ sx: number; sy: number; ox: number; oy: number } | null>(null)
  const [dragging, setDragging] = useState(false)

  if (win.minimized) return null

  const style: React.CSSProperties = win.maximized
    ? { position: 'fixed', top: 64, left: 224, right: 12, bottom: 48, zIndex: win.alwaysOnTop ? win.z + 500 : win.z }
    : { position: 'fixed', top: win.y, left: win.x, width: win.w, height: win.h, zIndex: win.alwaysOnTop ? win.z + 500 : win.z }

  return (
    <section
      aria-label={win.title}
      onMouseDown={() => onFocus(win.id)}
      style={{
        ...style,
        background: 'var(--cc-surface)',
        border: '1px solid var(--cc-border)',
        borderRadius: 10,
        display: 'flex',
        flexDirection: 'column',
        boxShadow: '0 20px 50px rgba(0,0,0,0.45)',
        overflow: 'hidden',
        resize: win.maximized ? 'none' : 'both',
      }}
    >
      <div
        onPointerDown={(e) => {
          onFocus(win.id)
          if (win.maximized) return
          dragRef.current = { sx: e.clientX, sy: e.clientY, ox: win.x, oy: win.y }
          setDragging(true)
          ;(e.currentTarget as HTMLElement).setPointerCapture(e.pointerId)
        }}
        onPointerMove={(e) => {
          if (!dragging || !dragRef.current) return
          onMove(win.id, Math.max(8, dragRef.current.ox + e.clientX - dragRef.current.sx), Math.max(58, dragRef.current.oy + e.clientY - dragRef.current.sy))
        }}
        onPointerUp={() => {
          dragRef.current = null
          setDragging(false)
        }}
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '8px 12px',
          background: 'var(--cc-emerald)',
          borderBottom: '1px solid var(--cc-border)',
          cursor: win.maximized ? 'default' : 'grab',
          userSelect: 'none',
        }}
      >
        <span style={{ fontSize: 12, fontWeight: 700, letterSpacing: 0.8, color: '#F7F2E7' }}>{win.title}</span>
        <div style={{ display: 'flex', gap: 6, alignItems: 'center' }} onPointerDown={(e) => e.stopPropagation()}>
          <button title="Always on top" onClick={() => onTogglePin(win.id)} style={{ background: 'transparent', border: 'none', color: win.alwaysOnTop ? '#38B889' : '#C7C0B0', cursor: 'pointer' }}><Pin size={12} /></button>
          <button title="Snap Left" onClick={() => onSnap(win.id, 'left')} style={{ background: 'transparent', border: 'none', color: '#C7C0B0', cursor: 'pointer' }}><Columns size={12} /></button>
          <button title="Snap Right" onClick={() => onSnap(win.id, 'right')} style={{ background: 'transparent', border: 'none', color: '#C5A46D', cursor: 'pointer', fontSize: 11, fontWeight: 700 }}>R</button>
          <button aria-label={`Minimize ${win.title}`} onClick={() => onToggleMin(win.id)} style={{ background: 'transparent', border: 'none', color: '#F7F2E7', cursor: 'pointer' }}><Minimize2 size={13} /></button>
          <button aria-label={`Maximize ${win.title}`} onClick={() => onToggleMax(win.id)} style={{ background: 'transparent', border: 'none', color: '#F7F2E7', cursor: 'pointer' }}><Maximize2 size={13} /></button>
          <button aria-label={`Close ${win.title}`} onClick={() => onClose(win.id)} style={{ background: 'transparent', border: 'none', color: '#D9534F', cursor: 'pointer' }}><X size={14} /></button>
        </div>
      </div>
      <div style={{ flex: 1, padding: 12, overflow: 'auto' }}>{children}</div>
    </section>
  )
}
