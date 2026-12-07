import React, { useEffect, useRef, useState } from 'react'
import { Disc3, Maximize2, Minimize2, Pause, Play, Radio, Search, Sliders, Sparkles, Volume2 } from 'lucide-react'

interface MusicStudioProps {
  authHeaders: () => HeadersInit
  ayatSpeaking: boolean
}

const BAND_FREQS = [60, 230, 910, 3600, 14000]
const BAND_LABELS = ['60Hz', '230Hz', '910Hz', '3.6kHz', '14kHz']

export const MusicStudio: React.FC<MusicStudioProps> = ({ authHeaders, ayatSpeaking }) => {
  const [tab, setTab] = useState<'player' | 'radio' | 'discover' | 'providers'>('player')
  const [statusData, setStatusData] = useState<any>(null)
  const [radioStations, setRadioStations] = useState<any[]>([])
  const [discoverData, setDiscoverData] = useState<any>(null)
  const [favorites, setFavorites] = useState<any[]>([])
  const [query, setQuery] = useState('')
  const [voiceCmd, setVoiceCmd] = useState('')
  const [voiceNote, setVoiceNote] = useState('')
  const [playing, setPlaying] = useState(false)
  const [currentTrack, setCurrentTrack] = useState<any>(null)
  const [volume, setVolume] = useState(0.75)
  const [eqBands, setEqBands] = useState<Record<string, number>>({ '60Hz': 1.5, '230Hz': 2.0, '910Hz': 3.5, '3.6kHz': 2.5, '14kHz': 1.0 })
  const [fullscreenVis, setFullscreenVis] = useState(false)
  const [sleepMin, setSleepMin] = useState(0)

  const audioRef = useRef<HTMLAudioElement | null>(null)
  const canvasRef = useRef<HTMLCanvasElement | null>(null)
  const filtersRef = useRef<BiquadFilterNode[]>([])
  const analyserRef = useRef<AnalyserNode | null>(null)
  const ctxRef = useRef<AudioContext | null>(null)

  const loadStatus = async () => {
    try {
      const r = await fetch('/api/music/status', { headers: authHeaders() })
      if (r.ok) {
        const d = await r.json()
        setStatusData(d)
        if (d.state?.eq_bands) setEqBands(d.state.eq_bands)
        if (d.state?.current_track) setCurrentTrack(d.state.current_track)
      }
      const rf = await fetch('/api/music/favorites', { headers: authHeaders() })
      if (rf.ok) setFavorites((await rf.json()).favorites || [])
    } catch {}
  }

  const loadRadio = async (tag = '') => {
    try {
      const r = await fetch(`/api/music/radio?tag=${encodeURIComponent(tag)}&country=IN&limit=12`, { headers: authHeaders() })
      if (r.ok) setRadioStations((await r.json()).stations || [])
    } catch {}
  }

  const loadDiscover = async (q = '', mood = 'peaceful') => {
    try {
      const r = await fetch(`/api/music/discover?q=${encodeURIComponent(q)}&mood=${encodeURIComponent(mood)}`, { headers: authHeaders() })
      if (r.ok) setDiscoverData(await r.json())
    } catch {}
  }

  useEffect(() => {
    loadStatus()
    loadRadio()
    loadDiscover()
  }, [])

  // Automatic voice ducking when AYAT is speaking
  useEffect(() => {
    if (audioRef.current) {
      audioRef.current.volume = ayatSpeaking ? Math.max(0.08, volume * 0.25) : volume
    }
  }, [ayatSpeaking, volume])

  // Sleep timer countdown
  useEffect(() => {
    if (sleepMin <= 0) return
    const id = window.setTimeout(() => {
      if (audioRef.current) audioRef.current.pause()
      setPlaying(false)
      setSleepMin(0)
    }, sleepMin * 60000)
    return () => window.clearTimeout(id)
  }, [sleepMin])

  // Update 5-band Web Audio EQ filters
  useEffect(() => {
    filtersRef.current.forEach((f, idx) => {
      f.gain.value = eqBands[BAND_LABELS[idx]] ?? 0
    })
  }, [eqBands])

  // Web Audio Visualizer render loop
  useEffect(() => {
    let raf = 0
    const draw = () => {
      const canvas = canvasRef.current
      if (canvas) {
        const ctx = canvas.getContext('2d')
        if (ctx) {
          const w = canvas.width
          const h = canvas.height
          ctx.fillStyle = '#0E1F1D'
          ctx.fillRect(0, 0, w, h)
          const bins = 40
          let data: Uint8Array<ArrayBuffer> | null = null
          if (analyserRef.current) {
            data = new Uint8Array(analyserRef.current.frequencyBinCount) as Uint8Array<ArrayBuffer>
            analyserRef.current.getByteFrequencyData(data)
          }
          const t = performance.now() * 0.0025
          for (let i = 0; i < bins; i++) {
            const amp = data && playing
              ? (data[i % data.length] || 0) / 255
              : (playing ? 0.25 + 0.45 * Math.abs(Math.sin(t + i * 0.35)) : 0.08)
            const barH = Math.max(4, amp * (h - 20))
            const bw = (w - 20) / bins
            ctx.fillStyle = i % 3 === 0 ? '#C5A46D' : '#38B889'
            ctx.fillRect(10 + i * bw, h - 10 - barH, Math.max(2, bw - 3), barH)
          }
        }
      }
      raf = requestAnimationFrame(draw)
    }
    raf = requestAnimationFrame(draw)
    return () => cancelAnimationFrame(raf)
  }, [playing, fullscreenVis])

  const initWebAudio = () => {
    if (ctxRef.current || !audioRef.current) return
    try {
      const Ctx = window.AudioContext || (window as any).webkitAudioContext
      if (!Ctx) return
      const ctx = new Ctx()
      const src = ctx.createMediaElementSource(audioRef.current)
      const filters = BAND_FREQS.map((freq, idx) => {
        const bq = ctx.createBiquadFilter()
        bq.type = idx === 0 ? 'lowshelf' : idx === BAND_FREQS.length - 1 ? 'highshelf' : 'peaking'
        bq.frequency.value = freq
        bq.gain.value = eqBands[BAND_LABELS[idx]] ?? 0
        return bq
      })
      const analyser = ctx.createAnalyser()
      analyser.fftSize = 128
      let node: AudioNode = src
      filters.forEach((f) => { node.connect(f); node = f })
      node.connect(analyser)
      analyser.connect(ctx.destination)
      ctxRef.current = ctx
      filtersRef.current = filters
      analyserRef.current = analyser
    } catch {}
  }

  const playTrack = (track: any, quiet = false) => {
    setCurrentTrack(track)
    if (!audioRef.current) return
    if (track?.stream_url) {
      audioRef.current.src = track.stream_url
      audioRef.current.crossOrigin = 'anonymous'
      initWebAudio()
      audioRef.current.play().then(() => setPlaying(true)).catch(() => setPlaying(false))
    } else {
      setPlaying(false)
      if (!quiet) setVoiceNote('Metadata-only track (no direct stream URL).')
    }
  }

  const togglePlay = () => {
    if (!audioRef.current) return
    if (playing) {
      audioRef.current.pause()
      setPlaying(false)
    } else if (audioRef.current.src) {
      initWebAudio()
      audioRef.current.play().then(() => setPlaying(true)).catch(() => {})
    }
  }

  const runVoiceCmd = async (e?: React.FormEvent) => {
    e?.preventDefault()
    if (!voiceCmd.trim()) return
    try {
      const hdrs = { ...(authHeaders() as Record<string, string>), 'Content-Type': 'application/json' }
      const r = await fetch('/api/music/command', {
        method: 'POST',
        headers: hdrs,
        body: JSON.stringify({ text: voiceCmd }),
      })
      if (r.ok) {
        const d = await r.json()
        setVoiceNote(d.note || d.action)
        const st = d.state?.state
        if (st?.eq_bands) setEqBands(st.eq_bands)
        if (d.action === 'open_visualizer') setFullscreenVis(true)
        if (st?.current_track) playTrack(st.current_track, true)
        if (d.action === 'duck_or_pause' && audioRef.current) {
          audioRef.current.pause()
          setPlaying(false)
        }
      }
    } catch {}
  }

  const saveFav = async (track: any) => {
    try {
      const r = await fetch('/api/music/favorite', {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify(track),
      })
      if (r.ok) setFavorites((await r.json()).favorites || [])
    } catch {}
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      <audio ref={audioRef} />

      <form onSubmit={runVoiceCmd} style={{ display: 'flex', gap: 6 }}>
        <input
          value={voiceCmd}
          onChange={(e) => setVoiceCmd(e.target.value)}
          placeholder='Try: "Play something peaceful", "Lower the bass", "Show music visuals"'
          aria-label="Music Voice Command"
          style={{ flex: 1, padding: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.35)', borderRadius: 4, fontSize: 12 }}
        />
        <button type="submit" style={{ padding: '6px 10px', background: '#C5A46D', color: '#171A1E', border: 'none', borderRadius: 4, fontWeight: 700, fontSize: 11, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
          <Sparkles size={13} /> Ask AYAT
        </button>
      </form>
      {voiceNote && <div style={{ fontSize: 11, color: '#38B889' }}>{voiceNote}</div>}

      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
        {([
          ['player', 'Player & EQ'],
          ['radio', 'Radio Browser'],
          ['discover', 'Discovery & Mixes'],
          ['providers', 'Favorites & Stack'],
        ] as const).map(([k, label]) => (
          <button
            key={k}
            onClick={() => setTab(k)}
            style={{ fontSize: 11, padding: '4px 8px', borderRadius: 4, border: '1px solid rgba(197,164,109,0.35)', background: tab === k ? '#C5A46D' : '#171A1E', color: tab === k ? '#171A1E' : '#F7F2E7', fontWeight: 600, cursor: 'pointer' }}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === 'player' && (
        <div style={{ display: 'grid', gap: 10 }}>
          <div style={{ position: fullscreenVis ? 'fixed' : 'relative', inset: fullscreenVis ? 20 : undefined, zIndex: fullscreenVis ? 999 : undefined, background: '#0E1F1D', borderRadius: 8, border: '1px solid rgba(197,164,109,0.4)', padding: 8 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
              <span style={{ fontSize: 11, color: '#C5A46D', fontWeight: 700 }}>
                <Disc3 size={12} style={{ verticalAlign: 'middle', marginRight: 4 }} />
                {currentTrack ? `${currentTrack.title} — ${currentTrack.artist}` : 'Ready to play · Select Radio or Local Track'}
                {ayatSpeaking && ' · (DUCKED FOR AYAT)'}
              </span>
              <button onClick={() => setFullscreenVis((f) => !f)} aria-label="Toggle Fullscreen Visualizer" style={{ background: 'transparent', border: 'none', color: '#C5A46D', cursor: 'pointer' }}>
                {fullscreenVis ? <Minimize2 size={14} /> : <Maximize2 size={14} />}
              </button>
            </div>
            <canvas ref={canvasRef} width={520} height={fullscreenVis ? 380 : 120} style={{ width: '100%', borderRadius: 6, display: 'block' }} />
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
            <button onClick={togglePlay} style={{ padding: '6px 12px', background: '#38B889', color: '#171A1E', border: 'none', borderRadius: 6, fontWeight: 700, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
              {playing ? <Pause size={14} /> : <Play size={14} />} {playing ? 'Pause' : 'Play'}
            </button>
            <label style={{ display: 'inline-flex', alignItems: 'center', gap: 6, fontSize: 11 }}>
              <Volume2 size={14} color="#C5A46D" />
              <input type="range" min={0} max={1} step={0.05} value={volume} onChange={(e) => setVolume(Number(e.target.value))} />
            </label>
            <select value={sleepMin} onChange={(e) => setSleepMin(Number(e.target.value))} style={{ padding: 4, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)', borderRadius: 4, fontSize: 11 }}>
              <option value={0}>Sleep Timer: Off</option>
              <option value={15}>15 min</option>
              <option value={30}>30 min</option>
              <option value={60}>60 min</option>
            </select>
          </div>

          <div style={{ padding: 8, background: '#171A1E', borderRadius: 6 }}>
            <div style={{ fontSize: 11, color: '#C5A46D', fontWeight: 700, marginBottom: 6 }}>
              <Sliders size={12} style={{ verticalAlign: 'middle', marginRight: 4 }} /> 5-Band Equalizer
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: 6 }}>
              {BAND_LABELS.map((b) => (
                <div key={b} style={{ textAlign: 'center', fontSize: 10 }}>
                  <div>{b}</div>
                  <input
                    type="range" min={-10} max={10} step={0.5}
                    value={eqBands[b] ?? 0}
                    onChange={(e) => setEqBands((p) => ({ ...p, [b]: Number(e.target.value) }))}
                    style={{ width: '100%' }}
                  />
                  <div style={{ color: '#38B889' }}>{eqBands[b] ?? 0}dB</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {tab === 'radio' && (
        <div style={{ display: 'grid', gap: 6, maxHeight: 260, overflowY: 'auto' }}>
          <div style={{ display: 'flex', gap: 6 }}>
            <button onClick={() => loadRadio('hindi')} style={{ fontSize: 11, padding: '3px 8px', background: '#103B36', color: '#F7F2E7', border: '1px solid #C5A46D', borderRadius: 4, cursor: 'pointer' }}>Hindi</button>
            <button onClick={() => loadRadio('urdu')} style={{ fontSize: 11, padding: '3px 8px', background: '#103B36', color: '#F7F2E7', border: '1px solid #C5A46D', borderRadius: 4, cursor: 'pointer' }}>Urdu / Ghazal</button>
            <button onClick={() => loadRadio('sufi')} style={{ fontSize: 11, padding: '3px 8px', background: '#103B36', color: '#F7F2E7', border: '1px solid #C5A46D', borderRadius: 4, cursor: 'pointer' }}>Sufi / Calm</button>
          </div>
          {radioStations.map((s) => (
            <div key={s.track_id} style={{ padding: 6, background: '#171A1E', borderRadius: 4, fontSize: 11, display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
              <span><Radio size={12} color="#38B889" style={{ verticalAlign: 'middle', marginRight: 4 }} /><b>{s.title}</b> · {s.artist}</span>
              <div style={{ display: 'flex', gap: 4 }}>
                <button onClick={() => playTrack(s)} style={{ fontSize: 10, padding: '2px 6px', background: '#38B889', color: '#171A1E', border: 'none', borderRadius: 4, cursor: 'pointer' }}>Play</button>
                <button onClick={() => saveFav(s)} style={{ fontSize: 10, padding: '2px 6px', background: 'transparent', color: '#C5A46D', border: '1px solid #C5A46D', borderRadius: 4, cursor: 'pointer' }}>Fav</button>
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === 'discover' && (
        <div style={{ display: 'grid', gap: 8, maxHeight: 260, overflowY: 'auto' }}>
          <div style={{ display: 'flex', gap: 6 }}>
            <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search MusicBrainz / catalog..." style={{ flex: 1, padding: 5, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)', borderRadius: 4, fontSize: 11 }} />
            <button onClick={() => loadDiscover(query, 'peaceful')} style={{ padding: '5px 10px', background: '#C5A46D', color: '#171A1E', border: 'none', borderRadius: 4, fontSize: 11, fontWeight: 700, cursor: 'pointer' }}><Search size={12} /> Search</button>
          </div>
          {(discoverData?.musicbrainz || []).map((m: any) => (
            <div key={m.track_id} style={{ padding: 6, background: '#171A1E', borderRadius: 4, fontSize: 11, display: 'flex', justifyContent: 'space-between' }}>
              <span><b>{m.title}</b> — {m.artist} ({m.license})</span>
              <button onClick={() => saveFav(m)} style={{ fontSize: 10, padding: '2px 6px', background: 'transparent', color: '#C5A46D', border: '1px solid #C5A46D', borderRadius: 4, cursor: 'pointer' }}>Save</button>
            </div>
          ))}
          {(discoverData?.local || []).map((l: any) => (
            <div key={l.track_id} style={{ padding: 6, background: '#171A1E', borderRadius: 4, fontSize: 11, display: 'flex', justifyContent: 'space-between' }}>
              <span><b>{l.title}</b> (Local)</span>
              <button onClick={() => playTrack(l)} style={{ fontSize: 10, padding: '2px 6px', background: '#38B889', color: '#171A1E', border: 'none', borderRadius: 4, cursor: 'pointer' }}>Play</button>
            </div>
          ))}
        </div>
      )}

      {tab === 'providers' && (
        <div style={{ display: 'grid', gap: 8, maxHeight: 260, overflowY: 'auto' }}>
          <div style={{ fontSize: 11, color: '#C5A46D', fontWeight: 700 }}>Favourites ({favorites.length})</div>
          {favorites.map((f) => (
            <div key={f.track_id} style={{ padding: 6, background: '#171A1E', borderRadius: 4, fontSize: 11, display: 'flex', justifyContent: 'space-between' }}>
              <span><b>{f.title}</b> — {f.artist}</span>
              {f.stream_url && <button onClick={() => playTrack(f)} style={{ fontSize: 10, padding: '2px 6px', background: '#38B889', color: '#171A1E', border: 'none', borderRadius: 4, cursor: 'pointer' }}>Play</button>}
            </div>
          ))}
          <div style={{ fontSize: 11, color: '#C5A46D', fontWeight: 700, marginTop: 4 }}>Free-First Music Stack Providers</div>
          {(statusData?.providers || []).map((p: any) => (
            <div key={p.id} style={{ padding: 5, background: '#171A1E', borderRadius: 4, fontSize: 11, display: 'flex', justifyContent: 'space-between' }}>
              <span><b>{p.name}</b> · {p.role}</span>
              <span style={{ color: '#38B889' }}>{p.license}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
