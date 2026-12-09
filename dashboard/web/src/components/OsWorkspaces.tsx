import React, { useEffect, useState } from 'react'
import { Check, Download, Folder, Globe, Play, Plus, RefreshCw, RotateCcw, Shield, Trash2, Volume2 } from 'lucide-react'

interface CommonProps {
  authHeaders: () => HeadersInit
  onError: (msg: string) => void
}

/** Web mirror of gui Browser + Web OS Host pages (dual-surface rule). */
export const DesktopHostPanel: React.FC<CommonProps> = ({ authHeaders, onError }) => {
  const [status, setStatus] = useState<any>(null)

  const load = async () => {
    try {
      const r = await fetch('/api/desktop/status', { headers: authHeaders() })
      if (!r.ok) throw new Error(`Desktop status HTTP ${r.status}`)
      setStatus(await r.json())
    } catch (e: any) {
      onError(e.message)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const browser = status?.browser
  const auto = status?.playwright_automation

  return (
    <div style={{ padding: 10, borderRadius: 8, background: '#171A1E', border: '1px solid rgba(197,164,109,0.2)', display: 'grid', gap: 8 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
        <h3 style={{ margin: 0, color: '#C5A46D', fontSize: 14, display: 'inline-flex', alignItems: 'center', gap: 6 }}>
          <Globe size={14} /> Desktop Host (dual-surface)
        </h3>
        <button
          onClick={load}
          style={{ padding: '4px 8px', borderRadius: 4, border: '1px solid rgba(197,164,109,0.35)', background: '#103B36', color: '#F7F2E7', fontSize: 11, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4 }}
        >
          <RefreshCw size={11} /> Refresh
        </button>
      </div>
      <div style={{ fontSize: 11, color: '#8E9994' }}>
        Mirrors the desktop Built-in Browser and Web OS Host pages. WebView2 is the UI browser; Playwright is automation-only.
      </div>
      {status ? (
        <div style={{ display: 'grid', gap: 4, fontSize: 12, fontFamily: 'ui-monospace, monospace' }}>
          <div>FROZEN · {String(status.frozen)}</div>
          <div>DATA DIR · {status.data_dir}</div>
          <div>BROWSER · {browser?.status || '—'} · {browser?.engine || 'none'}</div>
          <div style={{ color: '#C7C0B0' }}>{browser?.note}</div>
          <div>PLAYWRIGHT AUTOMATION · {auto?.status || '—'}</div>
        </div>
      ) : (
        <div style={{ fontSize: 12, color: '#8E9994' }}>Loading desktop status…</div>
      )}
    </div>
  )
}

export const VoiceStudioPanel: React.FC<
  CommonProps & {
    preferredVoice: string
    setPreferredVoice: (v: string) => void
    voiceStyle: string
    setVoiceStyle: (s: string) => void
    voiceSpeed: number
    setVoiceSpeed: (n: number) => void
  }
> = ({ authHeaders, onError, preferredVoice, setPreferredVoice, voiceStyle, setVoiceStyle, voiceSpeed, setVoiceSpeed }) => {
  const [text, setText] = useState('Assalamu Alaikum Tarik! Main AYAT hoon, aapki awaaz aur dill ki saathi.')
  const [diag, setDiag] = useState<any>(null)
  const [intel, setIntel] = useState<any>(null)
  const [analysis, setAnalysis] = useState<any>(null)
  const [personality, setPersonality] = useState('caring')
  const [synthResult, setSynthResult] = useState<any>(null)
  const [micLevel, setMicLevel] = useState(0)
  const [testingMic, setTestingMic] = useState(false)

  const loadDiag = async () => {
    try {
      const r = await fetch('/api/voice/diagnostics', { headers: authHeaders() })
      if (r.ok) setDiag(await r.json())
      const i = await fetch('/api/voice/intelligence', { headers: authHeaders() })
      if (i.ok) {
        const d = await i.json()
        setIntel(d)
        if (d.personality) setPersonality(d.personality)
      }
    } catch {}
  }

  useEffect(() => {
    loadDiag()
  }, [])

  const analyzeText = async () => {
    try {
      const r = await fetch('/api/voice/intelligence/analyze', {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify({ text, speed: voiceSpeed }),
      })
      if (!r.ok) throw new Error(`Analyze HTTP ${r.status}`)
      setAnalysis(await r.json())
    } catch (e: any) {
      onError(e.message)
    }
  }

  const savePersonality = async (pid: string) => {
    setPersonality(pid)
    try {
      const r = await fetch('/api/voice/intelligence/personality', {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify({ personality: pid }),
      })
      if (!r.ok) throw new Error(`Personality HTTP ${r.status}`)
      const d = await r.json()
      setIntel((prev: any) => ({ ...(prev || {}), personality: d.active, capabilities: { ...(prev?.capabilities || {}), personalities: d.personalities } }))
    } catch (e: any) {
      onError(e.message)
    }
  }

  const testSpeaker = async () => {
    onError('')
    try {
      const r = await fetch('/api/voice/synthesize', {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify({ text, preferred_voice: preferredVoice, style: voiceStyle, emotion: 'affectionate', speed: voiceSpeed }),
      })
      if (!r.ok) throw new Error(`Voice HTTP ${r.status}`)
      const d = await r.json()
      setSynthResult(d)
      if (d.ok && d.audio_b64) {
        const fmt = String(d.format || 'wav').toLowerCase()
        const mime = fmt.includes('mp3') || fmt.includes('mpeg')
          ? 'audio/mpeg'
          : fmt.includes('ogg')
            ? 'audio/ogg'
            : 'audio/wav'
        const a = new Audio(`data:${mime};base64,${d.audio_b64}`)
        await a.play()
      } else {
        onError(d.error || 'No audio returned — install edge-tts or set OPENAI_API_KEY')
      }
    } catch (e: any) {
      onError(e.message)
    }
  }

  const testMic = async () => {
    if (testingMic) return
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      setTestingMic(true)
      const Ctx = window.AudioContext || (window as any).webkitAudioContext
      const ctx = new Ctx()
      const src = ctx.createMediaStreamSource(stream)
      const analyser = ctx.createAnalyser()
      src.connect(analyser)
      const data = new Uint8Array(analyser.frequencyBinCount)
      const start = Date.now()
      const loop = () => {
        if (Date.now() - start > 3500) {
          stream.getTracks().forEach((t) => t.stop())
          ctx.close()
          setTestingMic(false)
          setMicLevel(0)
          return
        }
        analyser.getByteFrequencyData(data)
        const avg = data.reduce((a, b) => a + b, 0) / Math.max(1, data.length)
        setMicLevel(Math.min(100, Math.round((avg / 128) * 100)))
        requestAnimationFrame(loop)
      }
      loop()
    } catch (e: any) {
      onError(`Microphone permission/device error: ${e.message}`)
    }
  }

  return (
    <div style={{ display: 'grid', gap: 12 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h2 style={{ margin: 0, color: '#C5A46D', fontSize: 16 }}>Human Voice Intelligence Studio</h2>
        <button onClick={loadDiag} style={{ padding: '4px 9px', borderRadius: 6, background: '#171A1E', color: '#C5A46D', border: '1px solid rgba(197,164,109,0.3)', cursor: 'pointer', fontSize: 11 }}>
          <RefreshCw size={12} /> Refresh Status
        </button>
      </div>

      <div style={{ fontSize: 11, color: '#8E9994' }}>
        Phase {intel?.phase ?? 1} façade over existing Live + Whisper/VEXYL stack. Emotion labels are cues, not facts.
        SenseVoice / diarization / Bolo / Pipecat remain deferred adapters.
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: 8 }}>
        <label style={{ fontSize: 11, color: '#C7C0B0' }}>
          Voice Profile
          <select value={preferredVoice} onChange={(e) => setPreferredVoice(e.target.value)} style={{ width: '100%', marginTop: 4, padding: 6, borderRadius: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)' }}>
            <option value="">Auto (human neural ladder)</option>
            <option value="edge">Edge Neural Swara / Neerja (free)</option>
            <option value="nova">OpenAI Nova (ChatGPT voice)</option>
            <option value="shimmer">OpenAI Shimmer</option>
            <option value="vexyl_divya">VEXYL Divya (Hindi/Hinglish)</option>
            <option value="vexyl_zainab">VEXYL Zainab (Urdu)</option>
            <option value="simran">Sarvam Simran</option>
            <option value="gul">Azure Gul (Urdu)</option>
            <option value="aoede">Edge neural (Aoede label → Swara/Neerja; Live Aoede is desktop Home only)</option>
          </select>
        </label>
        <label style={{ fontSize: 11, color: '#C7C0B0' }}>
          Personality
          <select value={personality} onChange={(e) => savePersonality(e.target.value)} style={{ width: '100%', marginTop: 4, padding: 6, borderRadius: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)' }}>
            <option value="girlfriend">Girlfriend Companion (default heart)</option>
            <option value="sweet">Sweet</option>
            <option value="caring">Caring</option>
            <option value="affectionate">Affectionate</option>
            <option value="playful">Playful</option>
            <option value="intelligent">Intelligent</option>
            <option value="mature">Mature</option>
          </select>
        </label>
        <label style={{ fontSize: 11, color: '#C7C0B0' }}>
          Speaking Style
          <select value={voiceStyle} onChange={(e) => setVoiceStyle(e.target.value)} style={{ width: '100%', marginTop: 4, padding: 6, borderRadius: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)' }}>
            <option value="warm">Warm (Sweet &amp; Gentle)</option>
            <option value="affectionate">Affectionate</option>
            <option value="default">Default (Clear)</option>
          </select>
        </label>
        <label style={{ fontSize: 11, color: '#C7C0B0' }}>
          Speed ({voiceSpeed.toFixed(2)}x)
          <input type="range" min="0.7" max="1.3" step="0.05" value={voiceSpeed} onChange={(e) => setVoiceSpeed(parseFloat(e.target.value))} style={{ width: '100%', marginTop: 8 }} />
        </label>
      </div>

      <div style={{ display: 'flex', gap: 8 }}>
        <input value={text} onChange={(e) => setText(e.target.value)} style={{ flex: 1, padding: 8, borderRadius: 6, border: '1px solid rgba(197,164,109,0.3)', background: '#171A1E', color: '#F7F2E7', fontSize: 12 }} />
        <button onClick={analyzeText} style={{ padding: '8px 12px', borderRadius: 6, border: '1px solid #C5A46D', background: '#171A1E', color: '#C5A46D', fontWeight: 700, cursor: 'pointer' }}>
          Analyze
        </button>
        <button onClick={testSpeaker} style={{ padding: '8px 12px', borderRadius: 6, border: 'none', background: '#C5A46D', color: '#171A1E', fontWeight: 700, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 5 }}>
          <Volume2 size={14} /> Test Speaker
        </button>
        <button onClick={testMic} style={{ padding: '8px 12px', borderRadius: 6, border: '1px solid #38B889', background: '#171A1E', color: '#38B889', fontWeight: 700, cursor: 'pointer' }}>
          {testingMic ? `Mic: ${micLevel}%` : 'Test Mic'}
        </button>
      </div>

      {analysis?.ok && (
        <div style={{ fontSize: 11, padding: 8, borderRadius: 6, background: '#171A1E', border: '1px solid rgba(197,164,109,0.25)', display: 'grid', gap: 4 }}>
          <div>Language: <b style={{ color: '#C5A46D' }}>{analysis.language?.language}</b> · script {analysis.language?.script} · code-switch {String(analysis.language?.code_switching)}</div>
          <div>Emotion cue: <b style={{ color: '#38B889' }}>{analysis.emotion?.primary_emotion}</b> · intention {analysis.emotion?.intention} · uncertain {String(analysis.emotion?.uncertain)}</div>
          <div>Prosody: {analysis.prosody?.prosody_key} · pace {analysis.prosody?.controls?.pace}</div>
          <div style={{ color: '#8E9994' }}>{analysis.emotion?.honesty}</div>
        </div>
      )}

      {synthResult && (
        <div style={{ fontSize: 11, padding: 8, borderRadius: 6, background: '#171A1E', border: '1px solid rgba(56,184,137,0.3)' }}>
          Engine: <b>{synthResult.engine}</b> · Speaker: <b>{synthResult.speaker}</b> · Lang: {synthResult.language} · Latency: {synthResult.latency_ms}ms
          {synthResult.note && <div style={{ color: '#D9A441', marginTop: 3 }}>{synthResult.note}</div>}
        </div>
      )}

      {diag && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(210px, 1fr))', gap: 8, fontSize: 11 }}>
          <div style={{ padding: 8, borderRadius: 6, background: '#171A1E' }}>
            <b style={{ color: '#C5A46D' }}>VEXYL-TTS Server</b>
            <div>Status: <span style={{ color: diag.vexyl_tts?.online ? '#38B889' : '#D9A441' }}>{diag.vexyl_tts?.status}</span></div>
            <div>Speakers: Divya (hi/en), Zainab (ur)</div>
          </div>
          <div style={{ padding: 8, borderRadius: 6, background: '#171A1E' }}>
            <b style={{ color: '#C5A46D' }}>STT &amp; VAD</b>
            <div>Faster-Whisper: {diag.stt_engines?.faster_whisper?.installed ? 'INSTALLED' : 'NOT INSTALLED'}</div>
            <div>OpenAI Whisper API: {diag.stt_engines?.openai_whisper_api?.configured ? 'CONFIGURED' : 'NO KEY'}</div>
            <div>
              Silero VAD:{' '}
              {diag.stt_engines?.silero_vad?.ready
                ? 'LOADED'
                : diag.stt_engines?.silero_vad?.installed
                  ? 'OPTIONAL (lazy)'
                  : 'NOT INSTALLED'}
              {diag.stt_engines?.silero_vad?.probe_backend
                ? ` · probe=${diag.stt_engines.silero_vad.probe_backend}`
                : ''}
            </div>
            <div style={{ color: '#8E9994' }}>{diag.stt_engines?.silero_vad?.note || 'Energy fallback when Silero absent'}</div>
            <div>Listen: Web Speech (live) → Whisper / OpenAI</div>
          </div>
          <div style={{ padding: 8, borderRadius: 6, background: '#171A1E' }}>
            <b style={{ color: '#C5A46D' }}>Human Neural TTS</b>
            <div>Edge TTS: <span style={{ color: diag.neural_tts?.edge_tts?.installed ? '#38B889' : '#D9A441' }}>{diag.neural_tts?.edge_tts?.installed ? 'READY' : 'INSTALL edge-tts'}</span></div>
            <div>OpenAI TTS: {diag.neural_tts?.openai_tts?.configured ? 'READY' : 'NO KEY'}</div>
            <div>SAPI: last-resort only ({diag.windows_sapi?.available ? 'available' : 'n/a'})</div>
          </div>
        </div>
      )}

      {Array.isArray(intel?.specialists?.specialists) && (
        <div style={{ display: 'grid', gap: 6 }}>
          <b style={{ color: '#C5A46D', fontSize: 12 }}>Specialist components (not chat LLMs)</b>
          {intel.specialists.specialists.map((s: any) => (
            <div key={s.id} style={{ padding: 8, borderRadius: 6, background: '#171A1E', fontSize: 11, display: 'grid', gap: 2 }}>
              <div>
                <b style={{ color: '#F7F2E7' }}>{s.name}</b>
                {' · '}
                <span style={{ color: s.status === 'available' ? '#38B889' : '#D9A441' }}>{String(s.status || '').toUpperCase()}</span>
                {s.installed ? ' · installed' : ' · not installed'}
              </div>
              <div style={{ color: '#C7C0B0' }}>{s.role}</div>
              <div style={{ color: '#8E9994' }}>{s.detail}</div>
              {s.github && (
                <a href={s.github} target="_blank" rel="noreferrer" style={{ color: '#C5A46D' }}>
                  {s.github.replace('https://github.com/', 'github.com/')}
                </a>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

export const MemoryExplorerPanel: React.FC<CommonProps> = ({ authHeaders, onError }) => {
  const [mem, setMem] = useState<Record<string, Record<string, any>>>({})
  const [hits, setHits] = useState<any[]>([])
  const [q, setQ] = useState('')
  const [cat, setCat] = useState('notes')
  const [key, setKey] = useState('')
  const [val, setVal] = useState('')

  const load = async (query = q) => {
    try {
      const h = authHeaders()
      const [r, rr] = await Promise.all([
        fetch(`/api/memory?q=${encodeURIComponent(query)}`, { headers: h }),
        fetch(`/api/memory/retrieve?q=${encodeURIComponent(query)}&limit=16`, { headers: h }),
      ])
      if (!r.ok) throw new Error(`Memory HTTP ${r.status}`)
      const d = await r.json()
      setMem(d.memory || {})
      if (rr.ok) {
        const rd = await rr.json()
        setHits(rd.items || rd.results || rd.hits || [])
      } else {
        setHits([])
      }
    } catch (e: any) {
      onError(e.message)
    }
  }

  useEffect(() => {
    load('')
  }, [])

  const save = async () => {
    if (!key.trim() || !val.trim()) return
    const r = await fetch('/api/memory', {
      method: 'POST',
      headers: authHeaders(),
      body: JSON.stringify({ category: cat, key, value: val }),
    })
    if (r.ok) {
      setKey('')
      setVal('')
      load()
    }
  }

  const remove = async (c: string, k: string) => {
    const r = await fetch(`/api/memory/${encodeURIComponent(c)}/${encodeURIComponent(k)}`, { method: 'DELETE', headers: authHeaders() })
    if (r.ok) load()
  }

  const categories = Object.keys(mem)
  const relEntries = Object.entries(mem.relationships || {})
  const graphNodes = [
    { id: 'AYAT', kind: 'companion' },
    { id: 'Tarik', kind: 'user' },
    ...categories.map((c) => ({ id: c, kind: 'domain' })),
    ...relEntries.slice(0, 8).map(([k]) => ({ id: k, kind: 'relationship' })),
  ]
  const graphEdges = [
    { from: 'AYAT', to: 'Tarik', label: 'companion' },
    ...categories.map((c) => ({ from: 'AYAT', to: c, label: 'stores' })),
    ...relEntries.slice(0, 8).map(([k]) => ({ from: 'Tarik', to: k, label: 'relates' })),
  ]

  return (
    <div style={{ display: 'grid', gap: 10 }}>
      <h2 style={{ margin: 0, color: '#C5A46D', fontSize: 16 }}>Persistent Memory &amp; Knowledge Graph</h2>
      <p style={{ margin: 0, fontSize: 12, color: '#8E9994' }}>
        Category ledger + retrieve façade — not a fake vector graph. Empty domains stay empty.
      </p>
      <div style={{ display: 'flex', gap: 6 }}>
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search memory..." style={{ flex: 1, padding: 6, borderRadius: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)' }} />
        <button onClick={() => load(q)} style={{ padding: '6px 12px', borderRadius: 6, background: '#C5A46D', color: '#171A1E', border: 'none', fontWeight: 700, cursor: 'pointer' }}>Search</button>
      </div>
      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
        <select value={cat} onChange={(e) => setCat(e.target.value)} style={{ padding: 6, borderRadius: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)' }}>
          {['identity', 'preferences', 'projects', 'relationships', 'wishes', 'notes'].map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>
        <input value={key} onChange={(e) => setKey(e.target.value)} placeholder="Key..." style={{ width: 120, padding: 6, borderRadius: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)' }} />
        <input value={val} onChange={(e) => setVal(e.target.value)} placeholder="Value..." style={{ flex: 1, padding: 6, borderRadius: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)' }} />
        <button onClick={save} style={{ padding: '6px 12px', borderRadius: 6, background: '#38B889', color: '#171A1E', border: 'none', fontWeight: 700, cursor: 'pointer' }}>Save</button>
      </div>

      <div style={{ padding: 10, borderRadius: 8, background: '#12151A', border: '1px solid rgba(197,164,109,0.2)' }}>
        <div style={{ fontSize: 12, color: '#C5A46D', fontWeight: 700, marginBottom: 8 }}>Knowledge graph (domains)</div>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginBottom: 10 }}>
          {graphNodes.map((n) => (
            <span
              key={n.id}
              style={{
                padding: '4px 10px',
                borderRadius: 999,
                border: '1px solid rgba(197,164,109,0.35)',
                background: n.kind === 'companion' ? '#103B36' : n.kind === 'user' ? 'rgba(197,164,109,0.15)' : '#171A1E',
                color: '#F7F2E7',
                fontSize: 11,
              }}
            >
              {n.id}
            </span>
          ))}
          {!graphNodes.length && <span style={{ fontSize: 12, color: '#8E9994' }}>No nodes yet.</span>}
        </div>
        <div style={{ display: 'grid', gap: 4, fontSize: 11, color: '#C7C0B0', maxHeight: 120, overflowY: 'auto' }}>
          {graphEdges.map((e, i) => (
            <div key={i}>
              <b style={{ color: '#C5A46D' }}>{e.from}</b> —{e.label}→ <b style={{ color: '#38B889' }}>{e.to}</b>
            </div>
          ))}
        </div>
      </div>

      {!!hits.length && (
        <div style={{ display: 'grid', gap: 4 }}>
          <div style={{ fontSize: 12, color: '#C5A46D', fontWeight: 700 }}>Retrieve hits</div>
          {hits.slice(0, 8).map((h, i) => (
            <div key={i} style={{ fontSize: 12, padding: 6, background: '#171A1E', borderRadius: 6 }}>
              <b style={{ color: '#38B889' }}>[{h.domain || h.category || '?'}]</b> {h.key || h.title || ''} — {String(h.value || h.text || h.snippet || '').slice(0, 120)}
            </div>
          ))}
        </div>
      )}

      <div style={{ display: 'grid', gap: 6, maxHeight: 280, overflowY: 'auto' }}>
        {Object.entries(mem).map(([c, entries]) =>
          Object.entries(entries || {}).map(([k, entry]: [string, any]) => (
            <div key={`${c}.${k}`} style={{ padding: 8, borderRadius: 6, background: '#171A1E', display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: 12 }}>
              <div>
                <span style={{ color: '#C5A46D', fontWeight: 700 }}>[{c}] {k}:</span> {entry?.value}
              </div>
              <button onClick={() => remove(c, k)} aria-label={`Delete ${k}`} style={{ background: 'transparent', border: 'none', color: '#D9534F', cursor: 'pointer' }}>
                <Trash2 size={13} />
              </button>
            </div>
          ))
        )}
        {!Object.keys(mem).length && <div style={{ fontSize: 12, color: '#8E9994' }}>No memory entries yet.</div>}
      </div>
    </div>
  )
}

export const AgentsTasksPanel: React.FC<CommonProps> = ({ authHeaders, onError }) => {
  const [agents, setAgents] = useState<any[]>([])
  const [tasks, setTasks] = useState<any[]>([])
  const [title, setTitle] = useState('')
  const [agentId, setAgentId] = useState('ORIN')
  const [action, setAction] = useState('plan')
  const [authNote, setAuthNote] = useState('')

  const load = async () => {
    try {
      const r = await fetch('/api/agents', { headers: authHeaders() })
      if (r.status === 401) {
        setAuthNote('Authenticate to load ORIN agents and the task queue.')
        setAgents([])
        setTasks([])
        return
      }
      if (!r.ok) throw new Error(`Agents HTTP ${r.status}`)
      setAuthNote('')
      const d = await r.json()
      setAgents(d.agents || [])
      setTasks(d.recent_tasks || [])
    } catch (e: any) {
      onError(e.message)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const dispatch = async () => {
    if (!title.trim()) return
    const r = await fetch('/api/tasks', {
      method: 'POST',
      headers: authHeaders(),
      body: JSON.stringify({ title, agent_id: agentId, action }),
    })
    if (r.ok) {
      setTitle('')
      load()
    }
  }

  const approve = async (id: string) => {
    const r = await fetch(`/api/tasks/${encodeURIComponent(id)}/approve`, { method: 'POST', headers: authHeaders() })
    if (r.ok) load()
  }

  return (
    <div style={{ display: 'grid', gap: 10 }}>
      <h2 style={{ margin: 0, color: '#C5A46D', fontSize: 16 }}>ORIN 7-Agent Control Plane &amp; Task Queue</h2>
      {authNote && (
        <div style={{ padding: '8px 10px', borderRadius: 6, border: '1px solid rgba(217,164,65,0.45)', background: 'rgba(217,164,65,0.12)', fontSize: 12 }}>
          {authNote}
        </div>
      )}
      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
        <select value={agentId} onChange={(e) => setAgentId(e.target.value)} style={{ padding: 6, borderRadius: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)' }}>
          {agents.map((a) => (
            <option key={a.id} value={a.id}>{a.id}</option>
          ))}
        </select>
        <select value={action} onChange={(e) => setAction(e.target.value)} style={{ padding: 6, borderRadius: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)' }}>
          <option value="plan">plan (L0)</option>
          <option value="search">search (L1)</option>
          <option value="write">write (L2)</option>
          <option value="install">install (L3)</option>
        </select>
        <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Task description..." style={{ flex: 1, padding: 6, borderRadius: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)' }} />
        <button onClick={dispatch} style={{ padding: '6px 12px', borderRadius: 6, background: '#C5A46D', color: '#171A1E', border: 'none', fontWeight: 700, cursor: 'pointer' }}>Dispatch</button>
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(190px, 1fr))', gap: 6 }}>
        {agents.map((a) => (
          <div key={a.id} style={{ padding: 8, borderRadius: 6, background: '#171A1E', fontSize: 11 }}>
            <div style={{ fontWeight: 700, color: '#C5A46D' }}>{a.name}</div>
            <div style={{ color: '#8E9994' }}>{a.role}</div>
          </div>
        ))}
      </div>
      <div style={{ display: 'grid', gap: 6, maxHeight: 180, overflowY: 'auto' }}>
        {tasks.map((t) => (
          <div key={t.id} style={{ padding: 8, borderRadius: 6, background: '#171A1E', fontSize: 11, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span><b>[{t.agent_id}]</b> {t.title} · <span style={{ color: t.status === 'WAITING_APPROVAL' ? '#D9A441' : '#38B889' }}>{t.status}</span></span>
            {t.status === 'WAITING_APPROVAL' && (
              <button onClick={() => approve(t.id)} style={{ padding: '3px 8px', borderRadius: 4, background: '#38B889', color: '#171A1E', border: 'none', fontWeight: 700, cursor: 'pointer' }}>
                <Check size={11} /> Approve
              </button>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}

export const McpAutomationsPanel: React.FC<CommonProps> = ({ authHeaders, onError }) => {
  const [servers, setServers] = useState<any[]>([])
  const [autos, setAutos] = useState<any[]>([])
  const [mcpName, setMcpName] = useState('')
  const [mcpEndpoint, setMcpEndpoint] = useState('')
  const [autoName, setAutoName] = useState('')

  const load = async () => {
    try {
      const [r1, r2] = await Promise.all([
        fetch('/api/mcp', { headers: authHeaders() }),
        fetch('/api/automations', { headers: authHeaders() }),
      ])
      if (r1.ok) setServers((await r1.json()).servers || [])
      if (r2.ok) setAutos((await r2.json()).automations || [])
    } catch (e: any) {
      onError(e.message)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const addMcp = async () => {
    if (!mcpName.trim() || !mcpEndpoint.trim()) return
    const r = await fetch('/api/mcp', {
      method: 'POST',
      headers: authHeaders(),
      body: JSON.stringify({ name: mcpName, transport: 'http', endpoint: mcpEndpoint }),
    })
    if (r.ok) {
      setMcpName('')
      setMcpEndpoint('')
      load()
    }
  }

  const toggleMcp = async (id: string, enabled: boolean) => {
    await fetch(`/api/mcp/${encodeURIComponent(id)}/toggle`, {
      method: 'POST',
      headers: authHeaders(),
      body: JSON.stringify({ enabled }),
    })
    load()
  }

  const connectMcp = async (id: string) => {
    try {
      const r = await fetch(`/api/mcp/${encodeURIComponent(id)}/connect`, {
        method: 'POST',
        headers: authHeaders(),
      })
      const body = await r.json().catch(() => ({}))
      if (!r.ok) {
        onError(String(body.error || body.note || `MCP connect failed (${r.status})`))
      }
    } catch (e: any) {
      onError(e?.message || 'MCP connect failed')
    }
    load()
  }

  const addAuto = async () => {
    if (!autoName.trim()) return
    await fetch('/api/automations', {
      method: 'POST',
      headers: authHeaders(),
      body: JSON.stringify({ name: autoName, trigger_type: 'manual', schedule_or_event: 'on_demand' }),
    })
    setAutoName('')
    load()
  }

  const runAuto = async (id: string) => {
    await fetch(`/api/automations/${encodeURIComponent(id)}/run`, { method: 'POST', headers: authHeaders() })
    load()
  }

  return (
    <div style={{ display: 'grid', gap: 12 }}>
      <h2 style={{ margin: 0, color: '#C5A46D', fontSize: 16 }}>MCP Servers &amp; Automations</h2>
      <div style={{ display: 'flex', gap: 6 }}>
        <input value={mcpName} onChange={(e) => setMcpName(e.target.value)} placeholder="MCP Name..." style={{ width: 140, padding: 6, borderRadius: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)' }} />
        <input value={mcpEndpoint} onChange={(e) => setMcpEndpoint(e.target.value)} placeholder="Endpoint URL or command..." style={{ flex: 1, padding: 6, borderRadius: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)' }} />
        <button onClick={addMcp} style={{ padding: '6px 10px', borderRadius: 6, background: '#C5A46D', color: '#171A1E', border: 'none', fontWeight: 700, cursor: 'pointer' }}>Add MCP</button>
      </div>
      <div style={{ display: 'grid', gap: 6 }}>
        {servers.map((s) => (
          <div key={s.id} style={{ padding: 8, borderRadius: 6, background: '#171A1E', fontSize: 11, display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
            <div>
              <b style={{ color: '#C5A46D' }}>{s.name}</b> ({s.transport}) · <span style={{ color: '#8E9994' }}>{s.endpoint}</span>
            </div>
            <div style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
              <button
                onClick={() => connectMcp(s.id)}
                title="Run initialize + tools/list handshake — CONNECTED only on success"
                style={{ padding: '3px 8px', borderRadius: 4, border: 'none', background: '#C5A46D', color: '#171A1E', fontWeight: 700, cursor: 'pointer' }}
              >
                Connect
              </button>
              <button
                onClick={() => toggleMcp(s.id, !s.enabled)}
                title="Enabled only means the catalogue entry is on — not a live MCP session"
                style={{ padding: '3px 8px', borderRadius: 4, border: 'none', background: s.enabled ? '#38B889' : '#D9534F', color: '#171A1E', fontWeight: 700, cursor: 'pointer' }}
              >
                {String(s.status || (s.enabled ? 'REGISTERED' : 'DISABLED')).toUpperCase()}
              </button>
            </div>
          </div>
        ))}
      </div>

      <div style={{ display: 'flex', gap: 6, marginTop: 6 }}>
        <input value={autoName} onChange={(e) => setAutoName(e.target.value)} placeholder="New automation routine..." style={{ flex: 1, padding: 6, borderRadius: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)' }} />
        <button onClick={addAuto} style={{ padding: '6px 10px', borderRadius: 6, background: '#38B889', color: '#171A1E', border: 'none', fontWeight: 700, cursor: 'pointer' }}><Plus size={12} /> Create</button>
      </div>
      <div style={{ display: 'grid', gap: 6 }}>
        {autos.map((a) => (
          <div key={a.id} style={{ padding: 8, borderRadius: 6, background: '#171A1E', fontSize: 11, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span><b>{a.name}</b> ({a.trigger_type})</span>
            <button onClick={() => runAuto(a.id)} style={{ padding: '3px 8px', borderRadius: 4, background: '#C5A46D', color: '#171A1E', border: 'none', fontWeight: 700, cursor: 'pointer' }}><Play size={11} /> Run</button>
          </div>
        ))}
      </div>
    </div>
  )
}

export const FileManagerPanel: React.FC<CommonProps> = ({ authHeaders, onError }) => {
  const [subpath, setSubpath] = useState('')
  const [items, setItems] = useState<any[]>([])
  const [preview, setPreview] = useState<{ path: string; content: string } | null>(null)

  const loadDir = async (p: string) => {
    try {
      const r = await fetch(`/api/files/workspace?subpath=${encodeURIComponent(p)}`, { headers: authHeaders() })
      if (!r.ok) throw new Error(`Files HTTP ${r.status}`)
      const d = await r.json()
      setSubpath(p)
      setItems(d.items || [])
    } catch (e: any) {
      onError(e.message)
    }
  }

  const openFile = async (rel: string) => {
    const r = await fetch(`/api/files/read?path=${encodeURIComponent(rel)}`, { headers: authHeaders() })
    if (r.ok) setPreview(await r.json())
    else onError(`Cannot preview ${rel}`)
  }

  useEffect(() => {
    loadDir('')
  }, [])

  return (
    <div style={{ display: 'grid', gap: 10 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h2 style={{ margin: 0, color: '#C5A46D', fontSize: 16 }}>Workspace File Manager ({subpath || '/'})</h2>
        {subpath && (
          <button onClick={() => loadDir(subpath.split('/').slice(0, -1).join('/'))} style={{ padding: '4px 8px', borderRadius: 4, background: '#171A1E', color: '#C5A46D', border: '1px solid rgba(197,164,109,0.3)', cursor: 'pointer', fontSize: 11 }}>
            Up
          </button>
        )}
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(170px, 1fr))', gap: 6, maxHeight: 200, overflowY: 'auto' }}>
        {items.map((it) => (
          <button
            key={it.rel_path}
            onClick={() => (it.is_dir ? loadDir(it.rel_path) : openFile(it.rel_path))}
            style={{ textAlign: 'left', padding: 8, borderRadius: 6, background: '#171A1E', border: '1px solid rgba(197,164,109,0.2)', color: '#F7F2E7', fontSize: 11, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 6 }}
          >
            {it.is_dir ? <Folder size={13} color="#C5A46D" /> : null}
            <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{it.name}</span>
          </button>
        ))}
      </div>
      {preview && (
        <pre style={{ margin: 0, padding: 8, borderRadius: 6, background: '#171A1E', fontSize: 11, maxHeight: 180, overflow: 'auto', whiteSpace: 'pre-wrap' }}>
          {preview.content}
        </pre>
      )}
    </div>
  )
}

export const SecurityBackupPanel: React.FC<
  CommonProps & {
    token: string
    setToken: (t: string) => void
    reducedMotion: boolean
    setReducedMotion: (b: boolean) => void
    force2D: boolean
    setForce2D: (b: boolean) => void
    onResetLayout: () => void
  }
> = ({ authHeaders, onError, token, setToken, reducedMotion, setReducedMotion, force2D, setForce2D, onResetLayout }) => {
  const [backups, setBackups] = useState<any[]>([])
  const [settings, setSettings] = useState<any>(null)
  const [localOnly, setLocalOnly] = useState(false)

  const loadBackups = async () => {
    try {
      const r = await fetch('/api/backup', { headers: authHeaders() })
      if (r.ok) setBackups((await r.json()).backups || [])
    } catch {}
  }

  const loadSettings = async () => {
    try {
      const r = await fetch('/api/settings', { headers: authHeaders() })
      if (!r.ok) return
      const data = await r.json()
      setSettings(data)
      setLocalOnly(Boolean(data.local_only))
    } catch {}
  }

  useEffect(() => {
    loadBackups()
    loadSettings()
  }, [])

  const runBackup = async () => {
    try {
      const r = await fetch('/api/backup', { method: 'POST', headers: authHeaders() })
      if (!r.ok) throw new Error(`Backup HTTP ${r.status}`)
      await loadBackups()
    } catch (e: any) {
      onError(e.message)
    }
  }

  const saveLocalOnly = async (value: boolean) => {
    setLocalOnly(value)
    try {
      const r = await fetch('/api/settings', {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify({ local_only: value }),
      })
      if (!r.ok) throw new Error(`Settings HTTP ${r.status}`)
      await loadSettings()
    } catch (e: any) {
      onError(e.message)
    }
  }

  return (
    <div style={{ display: 'grid', gap: 12 }}>
      <h2 style={{ margin: 0, color: '#C5A46D', fontSize: 16 }}>Security, Backups &amp; Accessibility</h2>
      <DesktopHostPanel authHeaders={authHeaders} onError={onError} />
      {settings && (
        <div style={{ padding: 10, borderRadius: 8, background: '#171A1E', border: '1px solid rgba(197,164,109,0.2)', fontSize: 12 }}>
          <div style={{ color: '#C7C0B0', marginBottom: 6 }}>Live settings from `/api/settings`</div>
          <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13 }}>
            <input type="checkbox" checked={localOnly} onChange={(e) => saveLocalOnly(e.target.checked)} />
            Local-only LLM mode
          </label>
        </div>
      )}
      <div>
        <div style={{ fontSize: 12, marginBottom: 4, color: '#C7C0B0' }}>Session Bearer Token (from /login)</div>
        <input
          value={token}
          onChange={(e) => {
            setToken(e.target.value)
            sessionStorage.setItem('ayat_token', e.target.value)
            sessionStorage.setItem('jarvis_token', e.target.value)
          }}
          placeholder="Bearer token..."
          style={{ width: '100%', padding: 8, borderRadius: 6, border: '1px solid rgba(197,164,109,0.3)', background: '#171A1E', color: '#F7F2E7' }}
        />
      </div>
      <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13 }}>
        <input type="checkbox" checked={reducedMotion} onChange={(e) => setReducedMotion(e.target.checked)} />
        Reduced Motion Mode
      </label>
      <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13 }}>
        <input type="checkbox" checked={force2D} onChange={(e) => setForce2D(e.target.checked)} />
        Force 2D Fallback (Disable WebGL)
      </label>
      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
        <button onClick={runBackup} style={{ padding: '7px 12px', borderRadius: 6, border: 'none', background: '#C5A46D', color: '#171A1E', fontWeight: 700, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 5 }}>
          <Shield size={14} /> Create DB Backup
        </button>
        <button onClick={onResetLayout} style={{ padding: '7px 12px', borderRadius: 6, border: '1px solid rgba(197,164,109,0.35)', background: '#171A1E', color: '#F7F2E7', fontWeight: 600, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 5 }}>
          <RotateCcw size={14} /> Reset Window Layout
        </button>
      </div>
      {backups.length > 0 && (
        <div style={{ display: 'grid', gap: 4, fontSize: 11 }}>
          {backups.map((b) => (
            <div key={b.file} style={{ padding: 6, borderRadius: 4, background: '#171A1E', display: 'flex', justifyContent: 'space-between' }}>
              <span><Download size={11} /> {b.file}</span>
              <span style={{ color: '#8E9994' }}>{b.size_kb} KB</span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
