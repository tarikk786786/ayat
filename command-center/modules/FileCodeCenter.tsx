import React, { useEffect, useState } from 'react'
import Editor from '@monaco-editor/react'
import { FileCode, Folder, FolderPlus, GitBranch, RefreshCw, Save, Trash2, X } from 'lucide-react'
import { AyatClient } from '../services/ayatClient'

interface Props {
  client: AyatClient
  theme: 'dark' | 'light'
  onError: (msg: string) => void
}

interface OpenFile {
  path: string
  content: string
  dirty: boolean
}

function guessLang(path: string): string {
  if (path.endsWith('.py')) return 'python'
  if (path.endsWith('.ts') || path.endsWith('.tsx')) return 'typescript'
  if (path.endsWith('.js') || path.endsWith('.jsx')) return 'javascript'
  if (path.endsWith('.json')) return 'json'
  if (path.endsWith('.rs')) return 'rust'
  if (path.endsWith('.md')) return 'markdown'
  if (path.endsWith('.css')) return 'css'
  if (path.endsWith('.html')) return 'html'
  return 'plaintext'
}

export const FileCodeCenter: React.FC<Props> = ({ client, theme, onError }) => {
  const [subpath, setSubpath] = useState('')
  const [items, setItems] = useState<any[]>([])
  const [filter, setFilter] = useState('')
  const [openFiles, setOpenFiles] = useState<OpenFile[]>([])
  const [activePath, setActivePath] = useState('')
  const [gitInfo, setGitInfo] = useState<{ branch: string; status: string[] }>({ branch: '', status: [] })
  const [gitDiff, setGitDiff] = useState('')
  const [newFolderName, setNewFolderName] = useState('')
  const [opHistory, setOpHistory] = useState<string[]>([])

  const loadDir = async (p = subpath) => {
    try {
      const d = await client.get(`/api/files/workspace?subpath=${encodeURIComponent(p)}`)
      setSubpath(p)
      setItems(d.items || [])
    } catch (e: any) {
      onError(e.message)
    }
  }

  const loadGit = async () => {
    try {
      const [g, df] = await Promise.all([
        client.get('/api/cc/git/status'),
        client.get(`/api/cc/git/diff?path=${encodeURIComponent(activePath)}`),
      ])
      setGitInfo({ branch: g.branch || '', status: g.status || [] })
      setGitDiff(df.diff || '')
    } catch {}
  }

  useEffect(() => {
    loadDir('')
    loadGit()
  }, [])

  const openFile = async (rel: string) => {
    const existing = openFiles.find((f) => f.path === rel)
    if (existing) {
      setActivePath(rel)
      return
    }
    try {
      const d = await client.get(`/api/files/read?path=${encodeURIComponent(rel)}`)
      setOpenFiles((p) => [...p, { path: rel, content: d.content || '', dirty: false }])
      setActivePath(rel)
      setOpHistory((h) => [`Opened ${rel}`, ...h.slice(0, 14)])
    } catch (e: any) {
      onError(e.message)
    }
  }

  const saveActiveFile = async () => {
    const f = openFiles.find((x) => x.path === activePath)
    if (!f) return
    try {
      await client.post('/api/cc/files/write', { path: f.path, content: f.content })
      setOpenFiles((p) => p.map((x) => (x.path === f.path ? { ...x, dirty: false } : x)))
      setOpHistory((h) => [`Saved ${f.path}`, ...h.slice(0, 14)])
      loadGit()
    } catch (e: any) {
      onError(e.message)
    }
  }

  const createFolder = async () => {
    if (!newFolderName.trim()) return
    const target = subpath ? `${subpath}/${newFolderName.trim()}` : newFolderName.trim()
    await client.post('/api/cc/files/op', { op: 'mkdir', path: target })
    setOpHistory((h) => [`Created folder ${target}`, ...h.slice(0, 14)])
    setNewFolderName('')
    loadDir(subpath)
  }

  const deleteItem = async (rel: string) => {
    if (!window.confirm(`Delete ${rel}? This requires explicit confirmation.`)) return
    await client.post('/api/cc/files/op', { op: 'delete', path: rel, confirmed: true })
    setOpHistory((h) => [`Deleted ${rel}`, ...h.slice(0, 14)])
    loadDir(subpath)
  }

  const activeFile = openFiles.find((f) => f.path === activePath)
  const visibleItems = items.filter((it) => !filter || it.name.toLowerCase().includes(filter.toLowerCase()))

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '260px 1fr', gap: 12, minHeight: 500 }}>
      {/* File Explorer */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: 8, padding: 10, borderRadius: 10, background: 'var(--cc-surface-alt)', border: '1px solid var(--cc-border)' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <b style={{ fontSize: 12, color: 'var(--cc-gold)' }}>File Explorer</b>
          {subpath && (
            <button onClick={() => loadDir(subpath.split('/').slice(0, -1).join('/'))} style={{ fontSize: 11, padding: '2px 7px', borderRadius: 4, border: '1px solid var(--cc-border)', background: 'transparent', color: 'var(--cc-text)', cursor: 'pointer' }}>
              Up
            </button>
          )}
        </div>
        <input value={filter} onChange={(e) => setFilter(e.target.value)} placeholder="Search files..." style={{ padding: 6, borderRadius: 6, border: '1px solid var(--cc-border)', background: 'var(--cc-bg)', color: 'var(--cc-text)', fontSize: 11 }} />
        <div style={{ display: 'flex', gap: 4 }}>
          <input value={newFolderName} onChange={(e) => setNewFolderName(e.target.value)} placeholder="New folder..." style={{ flex: 1, padding: 5, borderRadius: 6, border: '1px solid var(--cc-border)', background: 'var(--cc-bg)', color: 'var(--cc-text)', fontSize: 11 }} />
          <button onClick={createFolder} title="Create Folder" style={{ padding: '4px 7px', borderRadius: 6, border: 'none', background: 'var(--cc-gold)', color: '#171A1E', cursor: 'pointer' }}><FolderPlus size={13} /></button>
        </div>

        <div style={{ flex: 1, maxHeight: 280, overflowY: 'auto', display: 'grid', gap: 3 }}>
          {visibleItems.map((it) => (
            <div key={it.rel_path} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 4 }}>
              <button
                onClick={() => (it.is_dir ? loadDir(it.rel_path) : openFile(it.rel_path))}
                style={{ flex: 1, textAlign: 'left', padding: '5px 6px', borderRadius: 5, border: 'none', background: activePath === it.rel_path ? 'var(--cc-emerald)' : 'transparent', color: 'var(--cc-text)', fontSize: 11, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 5, overflow: 'hidden' }}
              >
                {it.is_dir ? <Folder size={12} color="#C5A46D" /> : <FileCode size={12} color="#38B889" />}
                <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{it.name}</span>
              </button>
              <button onClick={() => deleteItem(it.rel_path)} title="Delete" style={{ background: 'transparent', border: 'none', color: '#D9534F', cursor: 'pointer' }}><Trash2 size={11} /></button>
            </div>
          ))}
        </div>

        <div style={{ borderTop: '1px solid var(--cc-border)', paddingTop: 6, fontSize: 10, color: 'var(--cc-muted)' }}>
          <div><GitBranch size={11} /> Branch: <b>{gitInfo.branch || 'N/A'}</b> ({gitInfo.status.length} changed)</div>
          {opHistory.slice(0, 3).map((op, i) => <div key={i}>{op}</div>)}
        </div>
      </div>

      {/* Monaco Code Studio */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: 8, padding: 10, borderRadius: 10, background: 'var(--cc-surface-alt)', border: '1px solid var(--cc-border)' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 6 }}>
          <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap' }}>
            {openFiles.map((f) => (
              <div key={f.path} style={{ display: 'inline-flex', alignItems: 'center', gap: 4, padding: '4px 8px', borderRadius: 6, background: f.path === activePath ? 'var(--cc-gold)' : 'var(--cc-bg)', color: f.path === activePath ? '#171A1E' : 'var(--cc-text)', fontSize: 11, fontWeight: 600 }}>
                <button onClick={() => setActivePath(f.path)} style={{ background: 'transparent', border: 'none', color: 'inherit', cursor: 'pointer' }}>
                  {f.path.split('/').pop()}{f.dirty ? ' *' : ''}
                </button>
                <button onClick={() => setOpenFiles((p) => p.filter((x) => x.path !== f.path))} style={{ background: 'transparent', border: 'none', color: 'inherit', cursor: 'pointer' }}><X size={11} /></button>
              </div>
            ))}
          </div>
          <div style={{ display: 'flex', gap: 6 }}>
            <button onClick={loadGit} style={{ padding: '5px 9px', borderRadius: 6, border: '1px solid var(--cc-border)', background: 'var(--cc-bg)', color: 'var(--cc-text)', fontSize: 11, cursor: 'pointer' }}><RefreshCw size={11} /> Git</button>
            <button onClick={saveActiveFile} disabled={!activeFile?.dirty} style={{ padding: '5px 10px', borderRadius: 6, border: 'none', background: '#38B889', color: '#171A1E', fontSize: 11, fontWeight: 700, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
              <Save size={12} /> Save
            </button>
          </div>
        </div>

        {activeFile ? (
          <div style={{ flex: 1, minHeight: 360, borderRadius: 8, overflow: 'hidden', border: '1px solid var(--cc-border)' }}>
            <Editor
              height="380px"
              theme={theme === 'dark' ? 'vs-dark' : 'light'}
              language={guessLang(activeFile.path)}
              value={activeFile.content}
              onChange={(val) =>
                setOpenFiles((p) => p.map((x) => (x.path === activeFile.path ? { ...x, content: val ?? '', dirty: true } : x)))
              }
            />
          </div>
        ) : (
          <div style={{ flex: 1, display: 'grid', placeItems: 'center', color: 'var(--cc-muted)', fontSize: 13 }}>
            Select a file from the File Explorer to inspect or edit in Monaco Code Studio.
          </div>
        )}

        {gitDiff && (
          <pre style={{ margin: 0, padding: 8, borderRadius: 6, background: 'var(--cc-bg)', fontSize: 10, maxHeight: 110, overflow: 'auto' }}>
            {gitDiff}
          </pre>
        )}
      </div>
    </div>
  )
}
