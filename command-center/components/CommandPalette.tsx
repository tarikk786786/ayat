import React, { useEffect, useMemo, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import { Command, ShieldAlert, Sparkles, Terminal, X } from 'lucide-react'
import { classifyAction } from '../security/permissions'

export interface PaletteCommand {
  id: string
  title: string
  category: string
  hint?: string
  action: () => void
  riskText?: string
}

interface Props {
  open: boolean
  onClose: () => void
  commands: PaletteCommand[]
  onNaturalLanguage: (query: string) => void
}

export const CommandPalette: React.FC<Props> = ({ open, onClose, commands, onNaturalLanguage }) => {
  const [query, setQuery] = useState('')
  const [pendingConfirm, setPendingConfirm] = useState<PaletteCommand | null>(null)

  useEffect(() => {
    if (open) {
      setQuery('')
      setPendingConfirm(null)
    }
  }, [open])

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    if (!q) return commands.slice(0, 14)
    return commands.filter(
      (c) =>
        c.title.toLowerCase().includes(q) ||
        c.category.toLowerCase().includes(q) ||
        (c.hint || '').toLowerCase().includes(q)
    )
  }, [commands, query])

  const trigger = (cmd: PaletteCommand) => {
    const perm = classifyAction(cmd.riskText || cmd.title)
    if (perm.requiresApproval && !pendingConfirm) {
      setPendingConfirm(cmd)
      return
    }
    cmd.action()
    onClose()
  }

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(10, 14, 15, 0.68)',
            backdropFilter: 'blur(6px)',
            zIndex: 2000,
            display: 'flex',
            alignItems: 'flex-start',
            justifyContent: 'center',
            paddingTop: '11vh',
          }}
          onClick={onClose}
        >
          <motion.div
            initial={{ y: -12, scale: 0.98 }}
            animate={{ y: 0, scale: 1 }}
            exit={{ y: -12, scale: 0.98 }}
            onClick={(e) => e.stopPropagation()}
            role="dialog"
            aria-label="Universal Command Palette"
            style={{
              width: 'min(640px, 92vw)',
              background: 'var(--cc-surface)',
              border: '1px solid var(--cc-border)',
              borderRadius: 12,
              boxShadow: '0 24px 64px rgba(0,0,0,0.55)',
              overflow: 'hidden',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '12px 16px', borderBottom: '1px solid var(--cc-border)' }}>
              <Command size={16} color="var(--cc-gold)" />
              <input
                autoFocus
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') {
                    if (filtered.length > 0 && !pendingConfirm) trigger(filtered[0])
                    else if (query.trim()) {
                      onNaturalLanguage(query.trim())
                      onClose()
                    }
                  }
                }}
                placeholder="Type a command, module, tool, or ask AYAT in natural language..."
                style={{ flex: 1, background: 'transparent', border: 'none', outline: 'none', color: 'var(--cc-text)', fontSize: 14 }}
              />
              <button onClick={onClose} aria-label="Close Command Palette" style={{ background: 'transparent', border: 'none', color: 'var(--cc-muted)', cursor: 'pointer' }}>
                <X size={16} />
              </button>
            </div>

            {pendingConfirm ? (
              <div style={{ padding: 16, display: 'grid', gap: 10 }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 8, color: '#D9A441', fontWeight: 700, fontSize: 13 }}>
                  <ShieldAlert size={16} /> Permission Approval Required
                </div>
                <div style={{ fontSize: 13 }}>
                  Action: <b>{pendingConfirm.title}</b> ({pendingConfirm.category})
                </div>
                <div style={{ display: 'flex', gap: 8 }}>
                  <button
                    onClick={() => {
                      pendingConfirm.action()
                      onClose()
                    }}
                    style={{ padding: '6px 14px', borderRadius: 6, border: 'none', background: '#38B889', color: '#171A1E', fontWeight: 700, cursor: 'pointer' }}
                  >
                    Approve &amp; Execute
                  </button>
                  <button
                    onClick={() => setPendingConfirm(null)}
                    style={{ padding: '6px 14px', borderRadius: 6, border: '1px solid var(--cc-border)', background: 'transparent', color: 'var(--cc-text)', cursor: 'pointer' }}
                  >
                    Cancel
                  </button>
                </div>
              </div>
            ) : (
              <div style={{ maxHeight: 340, overflowY: 'auto', padding: 8, display: 'grid', gap: 4 }}>
                {filtered.map((cmd) => (
                  <button
                    key={cmd.id}
                    onClick={() => trigger(cmd)}
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      padding: '9px 12px',
                      borderRadius: 8,
                      border: 'none',
                      background: 'transparent',
                      color: 'var(--cc-text)',
                      cursor: 'pointer',
                      textAlign: 'left',
                    }}
                  >
                    <div>
                      <div style={{ fontSize: 13, fontWeight: 600 }}>{cmd.title}</div>
                      {cmd.hint && <div style={{ fontSize: 11, color: 'var(--cc-muted)' }}>{cmd.hint}</div>}
                    </div>
                    <span style={{ fontSize: 10, padding: '2px 7px', borderRadius: 99, border: '1px solid var(--cc-border)', color: 'var(--cc-gold)' }}>
                      {cmd.category}
                    </span>
                  </button>
                ))}
                {query.trim() && (
                  <button
                    onClick={() => {
                      onNaturalLanguage(query.trim())
                      onClose()
                    }}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: 8,
                      padding: '9px 12px',
                      borderRadius: 8,
                      border: '1px dashed var(--cc-border)',
                      background: 'rgba(56,184,137,0.08)',
                      color: '#38B889',
                      cursor: 'pointer',
                      fontSize: 12,
                      fontWeight: 600,
                    }}
                  >
                    <Sparkles size={14} /> Ask AYAT: &ldquo;{query.trim()}&rdquo;
                  </button>
                )}
              </div>
            )}

            <div style={{ padding: '7px 14px', borderTop: '1px solid var(--cc-border)', fontSize: 11, color: 'var(--cc-muted)', display: 'flex', justifyContent: 'space-between' }}>
              <span><Terminal size={11} /> Ctrl+K Palette · Ctrl+Shift+T Terminal · Ctrl+Shift+L Logs</span>
              <span>Esc to close</span>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  )
}
