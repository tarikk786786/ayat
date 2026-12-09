import React, { useCallback, useEffect, useState } from 'react'
const useAutoAnimate = <T extends HTMLElement = HTMLDivElement>() => [React.useRef<T | null>(null)] as const
import { Brain, Eye, FlaskConical, Globe, Layers, Puzzle, RefreshCw, Search, Sparkles } from 'lucide-react'
import { SupportOrb } from '../visual/SupportOrb'
import type { AyatGesture, AyatOutfit, AyatState, AyatVisualMode } from './AyatCore3D'
import { AyatCore3D } from './AyatCore3D'

interface CommonProps {
  authHeaders: () => HeadersInit
  onError: (msg: string) => void
  hasToken?: boolean
}

type Load = 'idle' | 'loading' | 'ready' | 'error' | 'auth'

function Banner({ load, note }: { load: Load; note: string }) {
  if (!note) return null
  return (
    <div
      className={`ayat-cc-banner ${load === 'error' ? 'err' : 'warn'}`}
      role="status"
    >
      {note}
    </div>
  )
}

export const BrainPanel: React.FC<CommonProps & { onOpenProviders?: () => void }> = ({
  authHeaders,
  onError,
  hasToken,
}) => {
  const [load, setLoad] = useState<Load>('idle')
  const [note, setNote] = useState('')
  const [brain, setBrain] = useState<any>(null)
  const [models, setModels] = useState<any>(null)
  const [listRef] = useAutoAnimate()

  const refresh = useCallback(async () => {
    if (!hasToken) {
      setLoad('auth')
      setNote('Authenticate to load live brain / provider status.')
      return
    }
    setLoad('loading')
    setNote('')
    try {
      const [r1, r2] = await Promise.all([
        fetch('/api/brain/status', { headers: authHeaders() }),
        fetch('/api/models', { headers: authHeaders() }),
      ])
      if (r1.status === 401) {
        setLoad('auth')
        setNote('Unauthorized — paste bearer token in Settings or sign in via /login.')
        return
      }
      if (!r1.ok) throw new Error(`Brain HTTP ${r1.status}`)
      setBrain(await r1.json())
      if (r2.ok) setModels(await r2.json())
      setLoad('ready')
    } catch (e: any) {
      setLoad('error')
      setNote(e.message)
      onError(e.message)
    }
  }, [authHeaders, hasToken, onError])

  useEffect(() => {
    refresh()
  }, [refresh])

  return (
    <div className="ayat-op">
      <div className="ayat-cc-toolbar">
        <div>
          <h2 className="ayat-cc-title">
            <Brain size={16} style={{ marginRight: 8, verticalAlign: -2 }} />
            AI Brain &amp; providers
          </h2>
          <p className="ayat-cc-sub">Live orchestrator roles and configured providers — not demo tiles.</p>
        </div>
        <button type="button" className="ayat-btn" onClick={refresh}>
          <RefreshCw size={14} /> Refresh
        </button>
      </div>
      <Banner load={load} note={note || (load === 'loading' ? 'Loading brain status…' : '')} />
      <div ref={listRef} className="ayat-cc-stack">
        {(brain?.roles || []).map((r: any) => (
          <div key={r.key || r.title} className="ayat-cc-row">
            <div>
              <div className="ayat-cc-row-title">{r.title || r.key}</div>
              <div className="ayat-cc-row-meta">
                {r.model} · {r.purpose}
              </div>
            </div>
            <span style={{ color: r.state === 'READY' ? '#38B889' : '#D9A441', fontWeight: 700 }}>
              {r.state || 'UNKNOWN'}
            </span>
          </div>
        ))}
        {load === 'ready' && !(brain?.roles || []).length && (
          <p className="ayat-cc-empty">Brain returned no roles — check orchestrator configuration.</p>
        )}
      </div>
      {models?.providers && (
        <div style={{ marginTop: 14 }} className="ayat-cc-stack">
          <div className="ayat-cc-cell-h">Providers</div>
          {(models.providers || []).map((p: any) => (
            <div key={p.name} className="ayat-cc-row">
              <div className="ayat-cc-row-title">{p.name}</div>
              <span style={{ color: p.configured ? '#38B889' : '#D9A441' }}>
                {p.configured ? 'CONFIGURED' : 'UNCONFIGURED'}
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

export const SkillsPanel: React.FC<CommonProps & { hasToken?: boolean }> = ({
  authHeaders,
  onError,
  hasToken,
}) => {
  const [load, setLoad] = useState<Load>('idle')
  const [note, setNote] = useState('')
  const [skills, setSkills] = useState<any[]>([])
  const [name, setName] = useState('')
  const [purpose, setPurpose] = useState('')
  const [busy, setBusy] = useState('')
  const [listRef] = useAutoAnimate()

  const refresh = useCallback(async () => {
    if (!hasToken) {
      setLoad('auth')
      setNote('Authenticate to inspect the skill registry.')
      return
    }
    setLoad('loading')
    try {
      const r = await fetch('/api/skills', { headers: authHeaders() })
      if (r.status === 401) {
        setLoad('auth')
        setNote('Unauthorized.')
        return
      }
      if (!r.ok) throw new Error(`Skills HTTP ${r.status}`)
      const d = await r.json()
      setSkills(d.skills || [])
      setLoad('ready')
      setNote('')
    } catch (e: any) {
      setLoad('error')
      setNote(e.message)
      onError(e.message)
    }
  }, [authHeaders, hasToken, onError])

  useEffect(() => {
    refresh()
  }, [refresh])

  const createSkill = async () => {
    if (!name.trim()) return
    setBusy('create')
    try {
      const r = await fetch('/api/skills/create', {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify({ name, purpose }),
      })
      const d = await r.json().catch(() => ({}))
      if (!r.ok) throw new Error(d.error || `Create HTTP ${r.status}`)
      setName('')
      setPurpose('')
      await refresh()
    } catch (e: any) {
      onError(e.message)
    } finally {
      setBusy('')
    }
  }

  const testSkill = async (slug: string) => {
    setBusy(slug)
    try {
      const r = await fetch(`/api/skills/${encodeURIComponent(slug)}/test`, {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify({}),
      })
      const d = await r.json().catch(() => ({}))
      if (!r.ok) throw new Error(d.error || `Test HTTP ${r.status}`)
      setNote(`Smoke ${slug}: ${d.status || d.result?.status || JSON.stringify(d).slice(0, 120)}`)
      await refresh()
    } catch (e: any) {
      onError(e.message)
    } finally {
      setBusy('')
    }
  }

  return (
    <div className="ayat-op">
      <div className="ayat-cc-toolbar">
        <div>
          <h2 className="ayat-cc-title">
            <Layers size={16} style={{ marginRight: 8, verticalAlign: -2 }} />
            Skills &amp; actions
          </h2>
          <p className="ayat-cc-sub">Registry + honest smoke tests — never claims execution without a probe.</p>
        </div>
        <button type="button" className="ayat-btn" onClick={refresh}>
          <RefreshCw size={14} /> Refresh
        </button>
      </div>
      <Banner load={load} note={note || (load === 'loading' ? 'Loading skills…' : '')} />
      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 12 }}>
        <input
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Skill name"
          style={{ width: 140, padding: 8, borderRadius: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)' }}
        />
        <input
          value={purpose}
          onChange={(e) => setPurpose(e.target.value)}
          placeholder="Purpose"
          style={{ flex: 1, minWidth: 160, padding: 8, borderRadius: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)' }}
        />
        <button type="button" className="ayat-btn ayat-btn-active" disabled={busy === 'create'} onClick={createSkill}>
          {busy === 'create' ? 'Creating…' : 'Create'}
        </button>
      </div>
      <div ref={listRef} className="ayat-cc-stack" style={{ maxHeight: 420, overflow: 'auto' }}>
        {skills.filter((s) => s.name !== '_error').map((s) => (
          <div key={s.name || s.slug} className="ayat-cc-row">
            <div>
              <div className="ayat-cc-row-title">
                {s.name}{' '}
                <span style={{ color: '#38B889', fontSize: 11 }}>({s.status || s.state || 'registered'})</span>
              </div>
              <div className="ayat-cc-row-meta">{s.purpose || s.description || ''}</div>
            </div>
            <button
              type="button"
              className="ayat-btn"
              disabled={busy === (s.slug || s.name)}
              onClick={() => testSkill(s.slug || s.name)}
            >
              <FlaskConical size={12} /> {busy === (s.slug || s.name) ? 'Testing…' : 'Test'}
            </button>
          </div>
        ))}
        {load === 'ready' && !skills.length && <p className="ayat-cc-empty">No skills under skills/.</p>}
      </div>
    </div>
  )
}

export const DiscoverPanel: React.FC<CommonProps & { hasToken?: boolean }> = ({
  authHeaders,
  onError,
  hasToken,
}) => {
  const [q, setQ] = useState('')
  const [load, setLoad] = useState<Load>('idle')
  const [note, setNote] = useState('')
  const [data, setData] = useState<any>(null)

  const run = async () => {
    if (!q.trim()) return
    if (!hasToken) {
      setLoad('auth')
      setNote('Authenticate before discovery.')
      return
    }
    setLoad('loading')
    setNote('Searching GitHub / capability sources…')
    try {
      const r = await fetch(`/api/discover?q=${encodeURIComponent(q)}&remote=true`, { headers: authHeaders() })
      if (r.status === 401) {
        setLoad('auth')
        setNote('Unauthorized.')
        return
      }
      if (!r.ok) throw new Error(`Discover HTTP ${r.status}`)
      setData(await r.json())
      setLoad('ready')
      setNote('')
    } catch (e: any) {
      setLoad('error')
      setNote(e.message)
      onError(e.message)
    }
  }

  return (
    <div className="ayat-op">
      <div className="ayat-cc-toolbar">
        <div>
          <h2 className="ayat-cc-title">
            <Search size={16} style={{ marginRight: 8, verticalAlign: -2 }} />
            Discover
          </h2>
          <p className="ayat-cc-sub">Multi-source capability discovery against live APIs.</p>
        </div>
      </div>
      <Banner load={load} note={note} />
      <div style={{ display: 'flex', gap: 8, marginBottom: 12 }}>
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && run()}
          placeholder="Search GitHub, PyPI, npm, Hugging Face…"
          style={{ flex: 1, padding: 8, borderRadius: 6, border: '1px solid rgba(197,164,109,0.3)', background: '#171A1E', color: '#F7F2E7' }}
        />
        <button type="button" className="ayat-btn ayat-btn-active" onClick={run} disabled={load === 'loading'}>
          {load === 'loading' ? 'Searching…' : 'Discover'}
        </button>
      </div>
      {load === 'ready' && data && (
        <div style={{ display: 'grid', gap: 10 }}>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, fontSize: 11, color: '#8E9994' }}>
            {Object.entries(data.sources || {}).map(([src, st]) => (
              <span key={src} style={{ padding: '3px 8px', borderRadius: 4, border: '1px solid rgba(197,164,109,0.25)' }}>
                {src}: <b style={{ color: String(st) === 'OK' ? '#38B889' : '#D9A441' }}>{String(st)}</b>
              </span>
            ))}
            <span>{data.count ?? (data.results || []).length} hits</span>
          </div>
          <div style={{ display: 'grid', gap: 6, maxHeight: 360, overflowY: 'auto' }}>
            {(data.results || []).map((it: any, i: number) => (
              <div key={`${it.source}-${it.name}-${i}`} style={{ padding: 8, background: '#171A1E', borderRadius: 6, border: '1px solid rgba(197,164,109,0.2)', fontSize: 12 }}>
                <div style={{ fontWeight: 700, color: '#C5A46D' }}>
                  {it.source} · {it.name}
                </div>
                <div style={{ color: '#CBD5E1', marginTop: 4 }}>{it.description || 'No description'}</div>
                {it.install && (
                  <div style={{ color: '#8E9994', marginTop: 4, fontFamily: 'var(--ayat-font-mono)', fontSize: 10 }}>{it.install}</div>
                )}
              </div>
            ))}
            {!(data.results || []).length && <p className="ayat-cc-empty">No results for this query.</p>}
          </div>
        </div>
      )}
      {load === 'idle' && <p className="ayat-cc-empty">Enter a query to discover capabilities.</p>}
    </div>
  )
}

export const PerceptionPanel: React.FC<CommonProps & { hasToken?: boolean }> = ({
  authHeaders,
  onError,
  hasToken,
}) => {
  const [load, setLoad] = useState<Load>('idle')
  const [note, setNote] = useState('')
  const [cam, setCam] = useState<any>(null)
  const [audio, setAudio] = useState<any>(null)
  const [obs, setObs] = useState<any>(null)

  const refresh = useCallback(async () => {
    if (!hasToken) {
      setLoad('auth')
      setNote('Authenticate for perception / observability snapshots.')
      return
    }
    setLoad('loading')
    try {
      const hdr = authHeaders()
      const [a, o] = await Promise.all([
        fetch('/api/audio/status', { headers: hdr }).catch(() => null),
        fetch('/api/observability/system', { headers: hdr }).catch(() => null),
      ])
      if (a && a.status === 401) {
        setLoad('auth')
        setNote('Unauthorized.')
        return
      }
      if (a && a.ok) setAudio(await a.json())
      else setAudio({ ok: false, note: a ? `audio HTTP ${a.status}` : 'audio endpoint unavailable' })
      if (o && o.ok) setObs(await o.json())
      setCam({
        ok: false,
        note: 'Camera stream is owned by the desktop HUD (Qt). Web Perception reports device/API honesty only — no fake LIVE feed.',
      })
      setLoad('ready')
      setNote('')
    } catch (e: any) {
      setLoad('error')
      setNote(e.message)
      onError(e.message)
    }
  }, [authHeaders, hasToken, onError])

  useEffect(() => {
    refresh()
  }, [refresh])

  return (
    <div className="ayat-op">
      <div className="ayat-cc-toolbar">
        <div>
          <h2 className="ayat-cc-title">
            <Eye size={16} style={{ marginRight: 8, verticalAlign: -2 }} />
            Perception
          </h2>
          <p className="ayat-cc-sub">Camera / mic / system senses — honest unavailable states when sensors are not web-bound.</p>
        </div>
        <button type="button" className="ayat-btn" onClick={refresh}>
          <RefreshCw size={14} /> Refresh
        </button>
      </div>
      <Banner load={load} note={note || (load === 'loading' ? 'Probing sensors…' : '')} />
      <div className="ayat-cc-stack">
        <div className="ayat-cc-row">
          <div>
            <div className="ayat-cc-row-title">Camera</div>
            <div className="ayat-cc-row-meta">{cam?.note || '—'}</div>
          </div>
          <span style={{ color: '#D9A441' }}>DESKTOP-OWNED</span>
        </div>
        <div className="ayat-cc-row">
          <div>
            <div className="ayat-cc-row-title">Audio devices</div>
            <div className="ayat-cc-row-meta">
              {audio
                ? `inputs ${audio.inputs?.length ?? audio.audio_devices?.inputs?.length ?? '—'} · outputs ${audio.outputs?.length ?? audio.audio_devices?.outputs?.length ?? '—'}`
                : '—'}
            </div>
          </div>
          <span style={{ color: audio?.ok === false ? '#D9A441' : '#38B889' }}>
            {audio?.ok === false ? 'PARTIAL' : load === 'ready' ? 'PROBED' : '…'}
          </span>
        </div>
        {obs && (
          <pre className="ayat-cc-pre" style={{ maxHeight: 220 }}>
            {JSON.stringify(obs, null, 2).slice(0, 1800)}
          </pre>
        )}
      </div>
    </div>
  )
}

export const BrowserPanel: React.FC<CommonProps & { hasToken?: boolean }> = ({
  authHeaders,
  onError,
  hasToken,
}) => {
  const [url, setUrl] = useState('https://example.com')
  const [load, setLoad] = useState<Load>('idle')
  const [desktop, setDesktop] = useState<any>(null)
  const [note, setNote] = useState('')

  const refresh = useCallback(async () => {
    if (!hasToken) {
      setLoad('auth')
      setNote('Authenticate to read desktop browser engine status.')
      return
    }
    setLoad('loading')
    try {
      const r = await fetch('/api/desktop/status', { headers: authHeaders() })
      if (r.status === 401) {
        setLoad('auth')
        setNote('Unauthorized.')
        return
      }
      if (!r.ok) throw new Error(`Desktop status HTTP ${r.status}`)
      setDesktop(await r.json())
      setLoad('ready')
      setNote('')
    } catch (e: any) {
      setLoad('error')
      setNote(e.message)
      onError(e.message)
    }
  }, [authHeaders, hasToken, onError])

  useEffect(() => {
    refresh()
  }, [refresh])

  const openExternal = () => {
    const u = url.includes('://') ? url : `https://${url}`
    window.open(u, '_blank', 'noopener,noreferrer')
  }

  return (
    <div className="ayat-op">
      <div className="ayat-cc-toolbar">
        <div>
          <h2 className="ayat-cc-title">
            <Globe size={16} style={{ marginRight: 8, verticalAlign: -2 }} />
            Browser
          </h2>
          <p className="ayat-cc-sub">
            Web OS mirrors desktop WebView2 honesty. Embedded browser lives in the EXE Built-in Browser page — Playwright stays automation-only.
          </p>
        </div>
        <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
          <SupportOrb state={desktop?.browser?.ok ? 'listening' : 'idle'} size={48} label="Browser engine" />
          <button type="button" className="ayat-btn" onClick={refresh}>
            <RefreshCw size={14} /> Refresh
          </button>
        </div>
      </div>
      <Banner load={load} note={note} />
      <div style={{ display: 'flex', gap: 8, marginBottom: 12 }}>
        <input
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          style={{ flex: 1, padding: 8, borderRadius: 6, border: '1px solid rgba(197,164,109,0.3)', background: '#171A1E', color: '#F7F2E7' }}
        />
        <button type="button" className="ayat-btn ayat-btn-active" onClick={openExternal}>
          Open external
        </button>
      </div>
      <div className="ayat-cc-stack">
        <div className="ayat-cc-row">
          <div className="ayat-cc-row-title">Engine</div>
          <span style={{ color: desktop?.browser?.ok ? '#38B889' : '#D9A441' }}>
            {desktop?.browser?.status || 'UNKNOWN'} · {desktop?.browser?.engine || 'none'}
          </span>
        </div>
        <p className="ayat-cc-empty">{desktop?.browser?.note || desktop?.note || '—'}</p>
        <div className="ayat-cc-row">
          <div className="ayat-cc-row-title">Playwright automation</div>
          <span>{desktop?.playwright_automation?.status || '—'}</span>
        </div>
      </div>
    </div>
  )
}

export const PluginsPanel: React.FC<CommonProps> = ({ authHeaders, onError, hasToken }) => {
  const [load, setLoad] = useState<Load>('idle')
  const [note, setNote] = useState('')
  const [data, setData] = useState<any>(null)
  const [listRef] = useAutoAnimate()

  const refresh = useCallback(async () => {
    if (!hasToken) {
      setLoad('auth')
      setNote('Authenticate to load the plugin catalogue.')
      return
    }
    setLoad('loading')
    setNote('')
    try {
      const r = await fetch('/api/plugins', { headers: authHeaders() })
      if (r.status === 401) {
        setLoad('auth')
        setNote('Unauthorized — sign in to list plugins.')
        return
      }
      if (!r.ok) throw new Error(`Plugins HTTP ${r.status}`)
      setData(await r.json())
      setLoad('ready')
    } catch (e: any) {
      setLoad('error')
      setNote(e.message)
      onError(e.message)
    }
  }, [authHeaders, hasToken, onError])

  useEffect(() => {
    refresh()
  }, [refresh])

  const toggle = async (name: string, enabled: boolean) => {
    try {
      const r = await fetch(`/api/plugins/${encodeURIComponent(name)}/toggle`, {
        method: 'POST',
        headers: { ...authHeaders(), 'Content-Type': 'application/json' },
        body: JSON.stringify({ enabled }),
      })
      if (!r.ok) throw new Error(`Toggle HTTP ${r.status}`)
      await refresh()
    } catch (e: any) {
      onError(e.message)
    }
  }

  const plugins = data?.plugins || []

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
        <h2 style={{ margin: 0, color: '#C5A46D', fontSize: 16, display: 'flex', alignItems: 'center', gap: 8 }}>
          <Puzzle size={16} /> Plugins &amp; Tool Extensions
          <SupportOrb state={load === 'loading' ? 'thinking' : 'idle'} size={36} level={0.08} />
        </h2>
        <button type="button" className="ayat-btn" onClick={refresh}>
          <RefreshCw size={12} /> Refresh
        </button>
      </div>
      <p style={{ fontSize: 12, color: '#8E9994', marginTop: 0 }}>
        Drop-in <code>plugins/&lt;name&gt;.py</code> tools — Jarvis-style extensibility. Enabled by default when valid.
      </p>
      <Banner load={load} note={note} />
      {load === 'ready' && (
        <div style={{ fontSize: 11, color: '#C7C0B0', marginBottom: 8 }}>
          {data?.valid_count ?? 0} valid · {data?.enabled_count ?? 0} enabled · dir {data?.plugins_dir || '—'}
        </div>
      )}
      <div className="ayat-cc-stack" ref={listRef}>
        {!plugins.length && load === 'ready' && (
          <p className="ayat-cc-empty">No plugin files found (only _template.py is skipped). Add plugins/&lt;name&gt;.py to extend AYAT.</p>
        )}
        {plugins.map((p: any) => (
          <div key={p.name || p.file} className="ayat-cc-row" style={{ alignItems: 'flex-start' }}>
            <div style={{ flex: 1 }}>
              <div className="ayat-cc-row-title">
                {p.name}{' '}
                <span style={{ color: p.valid ? '#38B889' : '#D9534F', fontSize: 11 }}>
                  {p.valid ? (p.enabled ? 'ENABLED' : 'DISABLED') : 'INVALID'}
                </span>
              </div>
              <div className="ayat-cc-row-meta">{p.description || p.error || p.file}</div>
              {p.error && p.valid === false && (
                <div style={{ fontSize: 11, color: '#D9A441', marginTop: 4 }}>{p.error}</div>
              )}
            </div>
            {p.valid && (
              <button
                type="button"
                className={`ayat-btn ${p.enabled ? 'ayat-btn-active' : ''}`}
                onClick={() => toggle(p.name, !p.enabled)}
              >
                {p.enabled ? 'Disable' : 'Enable'}
              </button>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}

/** Dual-surface Desktop Manager — host paths + window honesty (native list is Windows GUI). */
export const DesktopManagerPanel: React.FC<CommonProps & { hasToken?: boolean }> = ({
  authHeaders,
  onError,
  hasToken,
}) => {
  const [load, setLoad] = useState<Load>('idle')
  const [note, setNote] = useState('')
  const [status, setStatus] = useState<any>(null)
  const [sys, setSys] = useState<any>(null)

  const refresh = useCallback(async () => {
    if (!hasToken) {
      setLoad('auth')
      setNote('Authenticate to load desktop host status.')
      return
    }
    setLoad('loading')
    try {
      const h = authHeaders()
      const [d, s] = await Promise.all([
        fetch('/api/desktop/status', { headers: h }),
        fetch('/api/observability/system', { headers: h }),
      ])
      if (d.status === 401) {
        setLoad('auth')
        setNote('Unauthorized.')
        return
      }
      if (d.ok) setStatus(await d.json())
      if (s.ok) setSys(await s.json())
      setLoad('ready')
      setNote('')
    } catch (e: any) {
      setLoad('error')
      setNote(e.message)
      onError(e.message)
    }
  }, [authHeaders, hasToken, onError])

  useEffect(() => {
    refresh()
  }, [refresh])

  const browser = status?.browser
  const auto = status?.playwright_automation

  return (
    <div className="ayat-op">
      <div className="ayat-cc-toolbar">
        <div>
          <h2 className="ayat-cc-title">
            <Layers size={16} style={{ marginRight: 8, verticalAlign: -2 }} />
            Desktop Manager
          </h2>
          <p className="ayat-cc-sub">
            Dual-surface with GUI Desktop Manager — host paths, WebView2 honesty, host resources. Native app window list stays on Windows EXE.
          </p>
        </div>
        <button type="button" className="ayat-btn" onClick={refresh}>
          <RefreshCw size={14} /> Refresh
        </button>
      </div>
      <Banner load={load} note={note} />
      {load === 'ready' && status && (
        <div style={{ display: 'grid', gap: 12 }}>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))', gap: 8 }}>
            {[
              ['Frozen EXE', String(status.frozen)],
              ['Data dir', status.data_dir || '—'],
              ['App dir', status.app_dir || '—'],
              ['Browser', `${browser?.status || '—'} · ${browser?.engine || 'none'}`],
              ['Playwright', auto?.status || '—'],
              ['CPU', sys?.cpu_pct != null ? `${sys.cpu_pct}%` : '—'],
              ['RAM', sys?.ram_pct != null ? `${sys.ram_pct}%` : '—'],
            ].map(([k, v]) => (
              <div key={String(k)} style={{ padding: 10, background: '#171A1E', borderRadius: 8, border: '1px solid rgba(197,164,109,0.2)' }}>
                <div style={{ fontSize: 10, color: '#8E9994' }}>{k}</div>
                <div style={{ fontSize: 13, color: '#F7F2E7', marginTop: 4, wordBreak: 'break-all' }}>{v}</div>
              </div>
            ))}
          </div>
          <p style={{ fontSize: 12, color: '#8E9994', margin: 0 }}>{browser?.note}</p>
          <p style={{ fontSize: 12, color: '#8E9994', margin: 0 }}>
            Internal floating windows are managed in Web OS Apps bar. Native FOCUS/MIN/MAX/SNAP list is on the desktop EXE Desktop Manager page (Windows).
          </p>
        </div>
      )}
    </div>
  )
}

/** Dual-surface Avatar Studio — procedural companion; SupportOrb stays support-only. */
export const AvatarStudioPanel: React.FC<{
  state: AyatState
  setState: (s: AyatState) => void
  outfit: AyatOutfit
  setOutfit: (o: AyatOutfit) => void
  hijab: boolean
  setHijab: (v: boolean) => void
  gesture: AyatGesture
  setGesture: (g: AyatGesture) => void
  visualMode: AyatVisualMode
  setVisualMode: (m: AyatVisualMode) => void
  audioLevel: number
  reducedMotion: boolean
  force2D: boolean
}> = ({
  state,
  setState,
  outfit,
  setOutfit,
  hijab,
  setHijab,
  gesture,
  setGesture,
  visualMode,
  setVisualMode,
  audioLevel,
  reducedMotion,
  force2D,
}) => {
  const states: AyatState[] = ['idle', 'listening', 'thinking', 'speaking', 'executing', 'completed', 'happy', 'concerned']
  const outfits: AyatOutfit[] = ['emerald_gold', 'cream_pearl', 'royal_olive']
  const gestures: AyatGesture[] = ['idle', 'salaam', 'namaste']

  return (
    <div className="ayat-op">
      <div className="ayat-cc-toolbar">
        <div>
          <h2 className="ayat-cc-title">
            <Sparkles size={16} style={{ marginRight: 8, verticalAlign: -2 }} />
            Avatar Studio
          </h2>
          <p className="ayat-cc-sub">
            Expressions, blink, gestures, lip-sync — procedural companion. Licensed VRM mesh still gated. SupportOrb is header/support chrome only.
          </p>
        </div>
        <SupportOrb state={state} level={audioLevel} size={48} label="Support only" />
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: 'minmax(240px, 320px) 1fr', gap: 16 }}>
        <div style={{ height: 320, borderRadius: 12, overflow: 'hidden', border: '1px solid rgba(197,164,109,0.25)', background: '#0B1210' }}>
          <AyatCore3D
            state={state}
            mode={visualMode}
            outfit={outfit}
            hijab={hijab}
            gesture={gesture}
            audioLevel={audioLevel}
            reducedMotion={reducedMotion}
            force2D={force2D}
            onCoreClick={() => setState(state === 'idle' ? 'listening' : 'idle')}
          />
        </div>
        <div style={{ display: 'grid', gap: 12, alignContent: 'start' }}>
          <div>
            <div style={{ fontSize: 11, color: '#8E9994', marginBottom: 6 }}>State</div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
              {states.map((s) => (
                <button key={s} type="button" className={`ayat-btn ${state === s ? 'ayat-btn-active' : ''}`} onClick={() => setState(s)}>
                  {s}
                </button>
              ))}
            </div>
          </div>
          <div>
            <div style={{ fontSize: 11, color: '#8E9994', marginBottom: 6 }}>Outfit / hijab / gesture</div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
              {outfits.map((o) => (
                <button key={o} type="button" className={`ayat-btn ${outfit === o ? 'ayat-btn-active' : ''}`} onClick={() => setOutfit(o)}>
                  {o.replace('_', ' ')}
                </button>
              ))}
              <button type="button" className="ayat-btn" onClick={() => setHijab(!hijab)}>{hijab ? 'Hijab on' : 'Hijab off'}</button>
              {gestures.map((g) => (
                <button key={g} type="button" className={`ayat-btn ${gesture === g ? 'ayat-btn-active' : ''}`} onClick={() => setGesture(g)}>
                  {g}
                </button>
              ))}
              <button type="button" className="ayat-btn" onClick={() => setVisualMode(visualMode === 'avatar' ? 'core' : 'avatar')}>
                {visualMode === 'avatar' ? 'Show particle core' : 'Show avatar'}
              </button>
            </div>
          </div>
          <p style={{ fontSize: 12, color: '#8E9994', margin: 0 }}>
            Lip-sync follows Voice Studio / Conversation audio level. Desktop EXE uses HUD mesh on HOME; this panel is the Web OS studio.
          </p>
        </div>
      </div>
    </div>
  )
}

export const IslamicKnowledgePanel: React.FC<CommonProps> = ({ authHeaders, onError, hasToken }) => {
  const [load, setLoad] = useState<Load>('idle')
  const [note, setNote] = useState('')
  const [data, setData] = useState<any>(null)
  const [q, setQ] = useState('')
  const [category, setCategory] = useState('All')
  const [listRef] = useAutoAnimate()

  const refresh = useCallback(async () => {
    if (!hasToken) {
      setLoad('auth')
      setNote('Authenticate to load Islamic knowledge.')
      return
    }
    setLoad('loading')
    setNote('')
    try {
      const params = new URLSearchParams()
      if (q.trim()) params.set('q', q.trim())
      if (category && category !== 'All') params.set('category', category)
      const r = await fetch(`/api/islamic?${params.toString()}`, { headers: authHeaders() })
      if (r.status === 401) {
        setLoad('auth')
        setNote('Session expired — re-authenticate.')
        return
      }
      if (!r.ok) throw new Error(`Islamic HTTP ${r.status}`)
      setData(await r.json())
      setLoad('ready')
    } catch (e: any) {
      setLoad('error')
      setNote(e?.message || 'Failed to load Islamic knowledge')
      onError(e?.message || 'Islamic knowledge failed')
    }
  }, [authHeaders, hasToken, onError, q, category])

  useEffect(() => {
    refresh()
  }, [refresh])

  const entries = data?.entries || []
  return (
    <div style={{ display: 'grid', gap: 12 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
        <h2 style={{ margin: 0, color: '#C5A46D', fontSize: 16 }}>Islamic Knowledge</h2>
        <button type="button" className="ayat-btn" onClick={refresh}><RefreshCw size={12} /> Refresh</button>
      </div>
      <Banner load={load} note={note} />
      {data && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: 8, fontSize: 11 }}>
          <div style={{ padding: 8, borderRadius: 6, background: '#171A1E' }}>
            <b style={{ color: '#C5A46D' }}>Hijri</b>
            <div>{data.hijri}</div>
          </div>
          <div style={{ padding: 8, borderRadius: 6, background: '#171A1E' }}>
            <b style={{ color: '#C5A46D' }}>Qibla</b>
            <div>{data.qibla?.bearing_deg}° · {data.qibla?.city}</div>
          </div>
          <div style={{ padding: 8, borderRadius: 6, background: '#171A1E' }}>
            <b style={{ color: '#C5A46D' }}>Salah (estimate)</b>
            <div>{Object.entries(data.salah || {}).filter(([k]) => k !== 'Sunrise').map(([k, v]) => `${k} ${v}`).join(' · ')}</div>
          </div>
        </div>
      )}
      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
        <select value={category} onChange={(e) => setCategory(e.target.value)} style={{ padding: 6, borderRadius: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)' }}>
          {['All', 'Quran', 'Hadith', 'Seerah', 'Tafsir', 'Duas', 'Adhkar'].map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search verified entries…" style={{ flex: 1, minWidth: 160, padding: 6, borderRadius: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)' }} />
      </div>
      <div ref={listRef} style={{ display: 'grid', gap: 8 }}>
        {load === 'ready' && !entries.length && <div style={{ color: '#8E9994', fontSize: 12 }}>No matching verified entries.</div>}
        {entries.map((item: any, idx: number) => (
          <div key={`${item.title}-${idx}`} style={{ padding: 10, borderRadius: 8, background: '#171A1E', border: '1px solid rgba(197,164,109,0.2)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}>
              <b style={{ color: '#F7F2E7' }}>{item.title}</b>
              <span style={{ color: '#C5A46D', fontSize: 11 }}>{item.category}</span>
            </div>
            <div style={{ color: '#A8D5C2', fontSize: 14, marginTop: 4 }}>{item.arabic}</div>
            <div style={{ color: '#8E9994', fontSize: 12, marginTop: 4 }}>{item.translation}</div>
            <div style={{ color: '#38B889', fontSize: 10, marginTop: 4 }}>Source: {item.source} · {item.grade}</div>
          </div>
        ))}
      </div>
      {data?.note && <div style={{ fontSize: 11, color: '#8E9994' }}>{data.note}</div>}
    </div>
  )
}

export const ResearchReportsPanel: React.FC<CommonProps> = ({ authHeaders, onError, hasToken }) => {
  const [load, setLoad] = useState<Load>('idle')
  const [note, setNote] = useState('')
  const [reports, setReports] = useState<any[]>([])
  const [content, setContent] = useState('')
  const [active, setActive] = useState('')

  const refresh = useCallback(async () => {
    if (!hasToken) {
      setLoad('auth')
      setNote('Authenticate to list research reports.')
      return
    }
    setLoad('loading')
    setNote('')
    try {
      const r = await fetch('/api/research', { headers: authHeaders() })
      if (r.status === 401) {
        setLoad('auth')
        setNote('Session expired — re-authenticate.')
        return
      }
      if (!r.ok) throw new Error(`Research HTTP ${r.status}`)
      const d = await r.json()
      setReports(d.reports || [])
      setLoad('ready')
      if (!(d.reports || []).length) setNote('No saved research reports in reports/ yet.')
    } catch (e: any) {
      setLoad('error')
      setNote(e?.message || 'Failed to list reports')
      onError(e?.message || 'Research list failed')
    }
  }, [authHeaders, hasToken, onError])

  useEffect(() => {
    refresh()
  }, [refresh])

  const openReport = async (name: string) => {
    try {
      const r = await fetch(`/api/research/${encodeURIComponent(name)}`, { headers: authHeaders() })
      if (!r.ok) throw new Error(`Open HTTP ${r.status}`)
      const d = await r.json()
      setActive(name)
      setContent(d.content || '')
    } catch (e: any) {
      onError(e?.message || 'Failed to open report')
    }
  }

  return (
    <div style={{ display: 'grid', gap: 12 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h2 style={{ margin: 0, color: '#C5A46D', fontSize: 16 }}>Research &amp; Reports</h2>
        <button type="button" className="ayat-btn" onClick={refresh}><RefreshCw size={12} /> Refresh</button>
      </div>
      <Banner load={load} note={note} />
      <div style={{ display: 'grid', gap: 6 }}>
        {reports.map((f) => (
          <div key={f.name} style={{ display: 'flex', justifyContent: 'space-between', gap: 8, padding: 8, borderRadius: 6, background: '#171A1E', fontSize: 12 }}>
            <span style={{ color: active === f.name ? '#C5A46D' : '#F7F2E7' }}>{f.name}</span>
            <button type="button" className="ayat-btn" onClick={() => openReport(f.name)}>Open</button>
          </div>
        ))}
      </div>
      {content && (
        <pre style={{ margin: 0, padding: 12, borderRadius: 8, background: '#0E1210', color: '#F7F2E7', fontSize: 12, whiteSpace: 'pre-wrap', maxHeight: 360, overflow: 'auto' }}>
          {content}
        </pre>
      )}
    </div>
  )
}
