import React, { useEffect, useRef, useState } from 'react'
import { Terminal as XTerm } from '@xterm/xterm'
import { FitAddon } from '@xterm/addon-fit'
import '@xterm/xterm/css/xterm.css'
import { Columns, Download, Plus, Play, Search, ShieldAlert, X } from 'lucide-react'
import { AyatClient } from '../services/ayatClient'

interface TermTab {
  id: string
  title: string
  shell: string
  cwd: string
  history: string[]
  logs: string[]
}

interface Props {
  client: AyatClient
  onError: (msg: string) => void
}

const XTermPane: React.FC<{
  tab: TermTab
  client: AyatClient
  onUpdateLogs: (id: string, line: string) => void
}> = ({ tab, client, onUpdateLogs }) => {
  const hostRef = useRef<HTMLDivElement | null>(null)
  const termRef = useRef<XTerm | null>(null)
  const [cmd, setCmd] = useState('')
  const [histIdx, setHistIdx] = useState(-1)
  const [history, setHistory] = useState<string[]>(tab.history)
  const [searchQ, setSearchQ] = useState('')
  const [pendingApproval, setPendingApproval] = useState<string | null>(null)
  const [running, setRunning] = useState(false)

  useEffect(() => {
    if (!hostRef.current) return
    const term = new XTerm({
      theme: { background: '#0E1315', foreground: '#F7F2E7', cursor: '#C5A46D' },
      fontSize: 12,
      fontFamily: 'Consolas, "Cascadia Mono", monospace',
      convertEol: true,
      rows: 16,
    })
    const fit = new FitAddon()
    term.loadAddon(fit)
    term.open(hostRef.current)
    fit.fit()
    term.writeln(`\x1b[33mAYAT Terminal (${tab.shell.toUpperCase()})\x1b[0m · Isolated Backend Service`)
    termRef.current = term
    const onResize = () => {
      try {
        fit.fit()
      } catch {}
    }
    window.addEventListener('resize', onResize)
    return () => {
      window.removeEventListener('resize', onResize)
      term.dispose()
    }
  }, [tab.id, tab.shell])

  const execute = async (command: string, approved = false) => {
    const clean = command.trim()
    if (!clean) return
    setRunning(true)
    setHistory((h) => [clean, ...h.slice(0, 49)])
    setHistIdx(-1)
    termRef.current?.writeln(`\x1b[36m$ ${clean}\x1b[0m`)
    onUpdateLogs(tab.id, `$ ${clean}`)
    try {
      const res = await client.post('/api/cc/terminal', {
        shell: tab.shell,
        command: clean,
        cwd: tab.cwd || undefined,
        approved,
      })
      if (res.stdout) {
        res.stdout.split(/\r?\n/).forEach((l: string) => termRef.current?.writeln(l))
        onUpdateLogs(tab.id, res.stdout)
      }
      if (res.stderr) {
        res.stderr.split(/\r?\n/).forEach((l: string) => termRef.current?.writeln(`\x1b[31m${l}\x1b[0m`))
        onUpdateLogs(tab.id, `[ERR] ${res.stderr}`)
      }
      setPendingApproval(null)
    } catch (e: any) {
      if (e.message.includes('403') || e.message.toLowerCase().includes('approval')) {
        setPendingApproval(clean)
        termRef.current?.writeln(`\x1b[33m[APPROVAL REQUIRED] Destructive command paused: ${clean}\x1b[0m`)
      } else {
        termRef.current?.writeln(`\x1b[31m[ERROR] ${e.message}\x1b[0m`)
      }
    } finally {
      setRunning(false)
    }
  }

  return (
    <div style={{ display: 'grid', gap: 8 }}>
      <div style={{ display: 'flex', gap: 6, alignItems: 'center', flexWrap: 'wrap' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 4, background: 'var(--cc-bg)', padding: '3px 8px', borderRadius: 6, border: '1px solid var(--cc-border)' }}>
          <Search size={12} color="var(--cc-muted)" />
          <input value={searchQ} onChange={(e) => setSearchQ(e.target.value)} placeholder="Filter logs..." style={{ background: 'transparent', border: 'none', color: 'var(--cc-text)', fontSize: 11, outline: 'none', width: 120 }} />
        </div>
        {searchQ && (
          <span style={{ fontSize: 11, color: 'var(--cc-gold)' }}>
            Matches: {tab.logs.filter((l) => l.toLowerCase().includes(searchQ.toLowerCase())).length}
          </span>
        )}
      </div>

      <div ref={hostRef} style={{ borderRadius: 8, overflow: 'hidden', border: '1px solid var(--cc-border)', minHeight: 240 }} />

      {pendingApproval && (
        <div style={{ padding: 8, borderRadius: 6, background: 'rgba(217,164,65,0.14)', border: '1px solid #D9A441', display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: 12 }}>
          <span><ShieldAlert size={13} /> Approve destructive command: <code>{pendingApproval}</code>?</span>
          <div style={{ display: 'flex', gap: 6 }}>
            <button onClick={() => execute(pendingApproval, true)} style={{ padding: '4px 10px', borderRadius: 4, border: 'none', background: '#38B889', color: '#171A1E', fontWeight: 700, cursor: 'pointer' }}>Approve</button>
            <button onClick={() => setPendingApproval(null)} style={{ padding: '4px 10px', borderRadius: 4, border: '1px solid var(--cc-border)', background: 'transparent', color: 'var(--cc-text)', cursor: 'pointer' }}>Cancel</button>
          </div>
        </div>
      )}

      <div style={{ display: 'flex', gap: 6 }}>
        <input
          value={cmd}
          onChange={(e) => setCmd(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter') {
              const c = cmd
              setCmd('')
              execute(c)
            }
            if (e.key === 'ArrowUp' && history.length) {
              const nxt = Math.min(history.length - 1, histIdx + 1)
              setHistIdx(nxt)
              setCmd(history[nxt])
            }
            if (e.key === 'ArrowDown') {
              const nxt = histIdx - 1
              if (nxt < 0) {
                setHistIdx(-1)
                setCmd('')
              } else {
                setHistIdx(nxt)
                setCmd(history[nxt])
              }
            }
          }}
          placeholder={`Run ${tab.shell} command...`}
          style={{ flex: 1, padding: '7px 10px', borderRadius: 6, border: '1px solid var(--cc-border)', background: 'var(--cc-bg)', color: 'var(--cc-text)', fontFamily: 'monospace', fontSize: 12 }}
        />
        <button
          onClick={() => {
            const c = cmd
            setCmd('')
            execute(c)
          }}
          disabled={running}
          style={{ padding: '7px 14px', borderRadius: 6, border: 'none', background: 'var(--cc-gold)', color: '#171A1E', fontWeight: 700, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 5 }}
        >
          <Play size={13} /> {running ? 'Running' : 'Run'}
        </button>
      </div>
    </div>
  )
}

export const TerminalCenter: React.FC<Props> = ({ client }) => {
  const [shells, setShells] = useState<{ id: string; name: string; installed: boolean }[]>([
    { id: 'powershell', name: 'PowerShell', installed: true },
    { id: 'cmd', name: 'Windows CMD', installed: true },
    { id: 'wsl', name: 'WSL Ubuntu', installed: false },
    { id: 'gitbash', name: 'Git Bash', installed: false },
  ])
  const [tabs, setTabs] = useState<TermTab[]>([
    { id: 't1', title: 'PowerShell 1', shell: 'powershell', cwd: '', history: [], logs: [] },
  ])
  const [activeId, setActiveId] = useState('t1')
  const [splitView, setSplitView] = useState(false)

  useEffect(() => {
    client.get('/api/cc/shells').then((d) => {
      if (d?.shells) setShells(d.shells)
    }).catch(() => {})
  }, [])

  const addTab = (shellId: string) => {
    const id = `t_${Date.now()}`
    setTabs((p) => [...p, { id, title: `${shellId.toUpperCase()} ${p.length + 1}`, shell: shellId, cwd: '', history: [], logs: [] }])
    setActiveId(id)
  }

  const exportLogs = () => {
    const active = tabs.find((t) => t.id === activeId)
    if (!active) return
    const blob = new Blob([active.logs.join('\n')], { type: 'text/plain' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `ayat-terminal-${active.shell}-${Date.now()}.log`
    a.click()
    URL.revokeObjectURL(url)
  }

  const appendLog = (id: string, line: string) => {
    setTabs((p) => p.map((t) => (t.id === id ? { ...t, logs: [...t.logs, line] } : t)))
  }

  const activeTab = tabs.find((t) => t.id === activeId) || tabs[0]
  const secondTab = splitView && tabs.length > 1 ? tabs.find((t) => t.id !== activeId) : null

  return (
    <div style={{ display: 'grid', gap: 10 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 8 }}>
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
          {tabs.map((t) => (
            <div key={t.id} style={{ display: 'inline-flex', alignItems: 'center', gap: 4, padding: '4px 10px', borderRadius: 6, background: t.id === activeId ? 'var(--cc-gold)' : 'var(--cc-surface-alt)', color: t.id === activeId ? '#171A1E' : 'var(--cc-text)', fontSize: 12, fontWeight: 600 }}>
              <button onClick={() => setActiveId(t.id)} style={{ background: 'transparent', border: 'none', color: 'inherit', cursor: 'pointer', fontWeight: 700 }}>{t.title}</button>
              {tabs.length > 1 && (
                <button onClick={() => setTabs((p) => p.filter((x) => x.id !== t.id))} style={{ background: 'transparent', border: 'none', color: 'inherit', cursor: 'pointer' }}><X size={11} /></button>
              )}
            </div>
          ))}
          {shells.filter((s) => s.installed).map((s) => (
            <button key={s.id} onClick={() => addTab(s.id)} style={{ padding: '4px 8px', borderRadius: 6, border: '1px solid var(--cc-border)', background: 'var(--cc-bg)', color: 'var(--cc-gold)', fontSize: 11, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
              <Plus size={11} /> {s.name}
            </button>
          ))}
        </div>

        <div style={{ display: 'flex', gap: 6 }}>
          <button onClick={() => setSplitView((v) => !v)} style={{ padding: '5px 9px', borderRadius: 6, border: '1px solid var(--cc-border)', background: splitView ? 'var(--cc-emerald)' : 'var(--cc-surface-alt)', color: 'var(--cc-text)', fontSize: 11, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
            <Columns size={12} /> Split
          </button>
          <button onClick={exportLogs} style={{ padding: '5px 9px', borderRadius: 6, border: '1px solid var(--cc-border)', background: 'var(--cc-surface-alt)', color: '#38B889', fontSize: 11, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
            <Download size={12} /> Export
          </button>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: secondTab ? '1fr 1fr' : '1fr', gap: 12 }}>
        <XTermPane tab={activeTab} client={client} onUpdateLogs={appendLog} />
        {secondTab && <XTermPane tab={secondTab} client={client} onUpdateLogs={appendLog} />}
      </div>
    </div>
  )
}
