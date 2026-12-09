import React, { useEffect, useRef, useState } from 'react'
import { Activity, Mic, MicOff, Play, RefreshCw, Volume2 } from 'lucide-react'

interface VoiceLabProps {
  authHeaders: () => HeadersInit
}

const TEST_PHRASES = [
  { label: 'Salaam Greeting (Hinglish)', lang: 'Hinglish', emotion: 'affectionate', text: 'Assalamu Alaikum, Tarik! Kaise ho? Alhamdulillah, tumse baat karke achha lagta hai.' },
  { label: 'Hindi Companion', lang: 'Hindi', emotion: 'caring', text: 'तारिक, आज तुम थोड़ा थके लग रहे हो। थोड़ा आराम कर लो।' },
  { label: 'Urdu (Zainab)', lang: 'Indian Urdu', emotion: 'calm', text: 'وعلیکم السلام طارق! امید ہے آپ بالکل خیریت سے ہوں گے۔' },
]

const MIC_PREF_KEY = 'ayat_mic_device_id'

export const VoiceLab: React.FC<VoiceLabProps> = ({ authHeaders }) => {
  const [diag, setDiag] = useState<any>(null)
  const [audioStatus, setAudioStatus] = useState<any>(null)
  const [res, setRes] = useState<any>(null)
  const [busy, setBusy] = useState(false)

  // Real browser microphone diagnostics state
  const [mics, setMics] = useState<MediaDeviceInfo[]>([])
  const [selectedMic, setSelectedMic] = useState<string>(() => localStorage.getItem(MIC_PREF_KEY) || '')
  const [permState, setPermState] = useState<string>('unknown')
  const [testingMic, setTestingMic] = useState(false)
  const [micStats, setMicStats] = useState<{
    rms: number
    peak: number
    noiseFloor: number
    sampleRate: number
    channels: number
    speechDetected: boolean
    error: string
  }>({ rms: 0, peak: 0, noiseFloor: 0, sampleRate: 0, channels: 0, speechDetected: false, error: '' })

  const streamRef = useRef<MediaStream | null>(null)
  const ctxRef = useRef<AudioContext | null>(null)
  const rafRef = useRef<number | null>(null)
  const canvasRef = useRef<HTMLCanvasElement | null>(null)

  const hdrs = () => ({ ...(authHeaders() as Record<string, string>), 'Content-Type': 'application/json' })

  const refreshDevices = async () => {
    try {
      if (navigator.permissions?.query) {
        const st = await navigator.permissions.query({ name: 'microphone' as PermissionName })
        setPermState(st.state)
      }
    } catch {}
    try {
      if (navigator.mediaDevices?.enumerateDevices) {
        const list = await navigator.mediaDevices.enumerateDevices()
        setMics(list.filter((d) => d.kind === 'audioinput'))
      }
    } catch {}
  }

  const loadDiag = async () => {
    try {
      const [r1, r2] = await Promise.all([
        fetch('/api/voice/diagnostics', { headers: authHeaders() }),
        fetch('/api/audio/status', { headers: authHeaders() }),
      ])
      if (r1.ok) setDiag(await r1.json())
      if (r2.ok) setAudioStatus(await r2.json())
    } catch {}
  }

  const stopMicTest = () => {
    if (rafRef.current) {
      cancelAnimationFrame(rafRef.current)
      rafRef.current = null
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop())
      streamRef.current = null
    }
    if (ctxRef.current) {
      ctxRef.current.close().catch(() => {})
      ctxRef.current = null
    }
    setTestingMic(false)
  }

  useEffect(() => {
    loadDiag()
    refreshDevices()
    const onChange = () => refreshDevices()
    navigator.mediaDevices?.addEventListener?.('devicechange', onChange)
    return () => {
      navigator.mediaDevices?.removeEventListener?.('devicechange', onChange)
      stopMicTest()
    }
  }, [])

  const startMicTest = async () => {
    if (testingMic) {
      stopMicTest()
      return
    }
    if (!navigator.mediaDevices?.getUserMedia) {
      setMicStats((s) => ({ ...s, error: 'Browser getUserMedia API unavailable (requires HTTPS or localhost).' }))
      return
    }
    try {
      const constraints: MediaStreamConstraints = {
        audio: {
          deviceId: selectedMic ? { exact: selectedMic } : undefined,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      }
      const stream = await navigator.mediaDevices.getUserMedia(constraints)
      streamRef.current = stream
      setPermState('granted')
      await refreshDevices()

      const track = stream.getAudioTracks()[0]
      const settings = track?.getSettings?.() || {}
      const AudioCtx = window.AudioContext || (window as any).webkitAudioContext
      const ctx = new AudioCtx()
      ctxRef.current = ctx
      const src = ctx.createMediaStreamSource(stream)
      const analyser = ctx.createAnalyser()
      analyser.fftSize = 256
      src.connect(analyser)

      const buf = new Float32Array(analyser.fftSize)
      let peakHold = 0
      let noiseEst = 0.01
      let speechFrames = 0
      setTestingMic(true)
      setMicStats({
        rms: 0,
        peak: 0,
        noiseFloor: 0,
        sampleRate: settings.sampleRate || ctx.sampleRate,
        channels: settings.channelCount || 1,
        speechDetected: false,
        error: '',
      })

      const tick = () => {
        if (!streamRef.current) return
        analyser.getFloatTimeDomainData(buf)
        let sq = 0
        let pk = 0
        for (let i = 0; i < buf.length; i++) {
          const v = Math.abs(buf[i])
          sq += v * v
          if (v > pk) pk = v
        }
        const rms = Math.sqrt(sq / buf.length)
        peakHold = Math.max(peakHold * 0.96, pk)
        if (rms < 0.03) {
          noiseEst = noiseEst * 0.92 + rms * 0.08
        }
        if (rms > Math.max(0.025, noiseEst * 2.5)) {
          speechFrames += 1
        }
        setMicStats({
          rms: Number(rms.toFixed(4)),
          peak: Number(peakHold.toFixed(4)),
          noiseFloor: Number(noiseEst.toFixed(4)),
          sampleRate: settings.sampleRate || ctx.sampleRate,
          channels: settings.channelCount || 1,
          speechDetected: speechFrames >= 4,
          error: '',
        })

        // Draw live waveform
        const canvas = canvasRef.current
        if (canvas) {
          const c2d = canvas.getContext('2d')
          if (c2d) {
            c2d.fillStyle = '#0B1312'
            c2d.fillRect(0, 0, canvas.width, canvas.height)
            c2d.strokeStyle = speechFrames >= 4 ? '#38B889' : '#C5A46D'
            c2d.lineWidth = 1.6
            c2d.beginPath()
            const step = canvas.width / buf.length
            for (let i = 0; i < buf.length; i++) {
              const x = i * step
              const y = (0.5 + buf[i] * 1.8) * canvas.height
              if (i === 0) c2d.moveTo(x, y)
              else c2d.lineTo(x, y)
            }
            c2d.stroke()
          }
        }
        rafRef.current = requestAnimationFrame(tick)
      }
      rafRef.current = requestAnimationFrame(tick)
    } catch (e: any) {
      setPermState('denied')
      setMicStats((s) => ({ ...s, error: e?.message || 'Microphone access denied or unavailable.' }))
      stopMicTest()
    }
  }

  const runSample = async (phrase: typeof TEST_PHRASES[0]) => {
    setBusy(true)
    try {
      const r = await fetch('/api/voice/synthesize', {
        method: 'POST',
        headers: hdrs(),
        body: JSON.stringify({ text: phrase.text, emotion: phrase.emotion, style: 'warm' }),
      })
      const d = await r.json()
      setRes(d)
      if (d.ok && d.audio_b64) {
        const audio = new Audio(`data:audio/wav;base64,${d.audio_b64}`)
        audio.play().catch(() => {})
      }
    } finally {
      setBusy(false)
    }
  }

  const meterPct = Math.min(100, Math.round(micStats.rms * 420))

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      {/* Microphone Diagnostics & Hardware Tester */}
      <div style={{ padding: 10, background: '#111D1B', borderRadius: 8, border: '1px solid rgba(56,184,137,0.3)', display: 'grid', gap: 8 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
          <span style={{ fontSize: 11, fontWeight: 700, color: '#38B889' }}>
            <Mic size={12} style={{ verticalAlign: 'middle', marginRight: 4 }} />
            MICROPHONE DIAGNOSTICS · Permission: {permState.toUpperCase()}
          </span>
          <div style={{ display: 'flex', gap: 6 }}>
            <button onClick={() => { refreshDevices(); loadDiag() }} title="Refresh Audio Devices" style={{ fontSize: 10, padding: '4px 8px', background: '#171A1E', color: '#C5A46D', border: '1px solid rgba(197,164,109,0.35)', borderRadius: 4, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
              <RefreshCw size={10} /> Refresh
            </button>
            <button onClick={startMicTest} style={{ fontSize: 10, padding: '4px 10px', background: testingMic ? '#D9534F' : '#38B889', color: '#171A1E', border: 'none', borderRadius: 4, fontWeight: 700, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
              {testingMic ? <MicOff size={10} /> : <Mic size={10} />}
              {testingMic ? 'Stop Mic Test' : 'TEST MICROPHONE'}
            </button>
          </div>
        </div>

        <select
          aria-label="Select Input Microphone"
          value={selectedMic}
          onChange={(e) => {
            setSelectedMic(e.target.value)
            localStorage.setItem(MIC_PREF_KEY, e.target.value)
          }}
          style={{ padding: '5px 8px', borderRadius: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)', fontSize: 11 }}
        >
          <option value="">System Default Microphone ({mics.length} detected)</option>
          {mics.map((m, idx) => (
            <option key={m.deviceId || idx} value={m.deviceId}>{m.label || `Microphone ${idx + 1} (grant permission to reveal name)`}</option>
          ))}
        </select>

        <div style={{ height: 8, background: '#0B1312', borderRadius: 99, overflow: 'hidden', border: '1px solid rgba(197,164,109,0.2)' }}>
          <div style={{ width: `${meterPct}%`, height: '100%', background: micStats.speechDetected ? '#38B889' : '#C5A46D', transition: 'width 60ms linear' }} />
        </div>
        <canvas ref={canvasRef} width={360} height={44} style={{ width: '100%', height: 44, borderRadius: 6, border: '1px solid rgba(197,164,109,0.16)' }} />

        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', fontSize: 10, color: '#9DB5AE' }}>
          <span>RMS: <b style={{ color: '#F7F2E7' }}>{micStats.rms}</b></span>
          <span>Peak: <b style={{ color: '#F7F2E7' }}>{micStats.peak}</b></span>
          <span>Noise Floor: <b style={{ color: '#F7F2E7' }}>{micStats.noiseFloor}</b></span>
          <span>Rate: <b style={{ color: '#F7F2E7' }}>{micStats.sampleRate || audioStatus?.sample_rate || '—'} Hz</b></span>
          <span>Channels: <b style={{ color: '#F7F2E7' }}>{micStats.channels || '—'}</b></span>
          <span>Speech: <b style={{ color: micStats.speechDetected ? '#38B889' : '#D9A441' }}>{micStats.speechDetected ? 'DETECTED' : testingMic ? 'LISTENING — SPEAK NOW' : 'IDLE'}</b></span>
        </div>

        {micStats.error && <div style={{ fontSize: 10, color: '#D9534F' }}>Error: {micStats.error}</div>}
      </div>

      {/* TTS & Backend Diagnostics */}
      <div style={{ fontSize: 11, color: '#C5A46D', fontWeight: 700 }}>
        <Volume2 size={12} style={{ verticalAlign: 'middle', marginRight: 4 }} />
        VEXYL-TTS Primary: {diag?.vexyl_tts?.online ? 'ONLINE' : 'OFFLINE (Female SAPI Fallback Active)'} · Speakers: Divya (hi-IN), Zainab (ur-IN)
      </div>

      <div style={{ display: 'grid', gap: 6 }}>
        {TEST_PHRASES.map((p) => (
          <div key={p.label} style={{ padding: 7, background: '#171A1E', borderRadius: 4, fontSize: 11, display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
            <div>
              <div><b>{p.label}</b> · Emotion: {p.emotion}</div>
              <div style={{ color: '#94A3B8', fontSize: 10 }}>{p.text}</div>
            </div>
            <button disabled={busy} onClick={() => runSample(p)} style={{ fontSize: 10, padding: '4px 8px', background: '#38B889', color: '#171A1E', border: 'none', borderRadius: 4, fontWeight: 700, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 3 }}>
              <Play size={10} /> Test
            </button>
          </div>
        ))}
      </div>

      {res && (
        <div style={{ padding: 8, background: '#171A1E', borderRadius: 6, fontSize: 11 }}>
          <div><Activity size={11} color="#38B889" style={{ verticalAlign: 'middle', marginRight: 4 }} /><b>Engine:</b> {res.engine || 'N/A'} · <b>Speaker:</b> {res.speaker || 'N/A'} · <b>Latency:</b> {res.latency_ms ?? 0}ms</div>
          <div style={{ color: res.fallback ? '#D9A441' : '#38B889', fontSize: 10 }}>{res.note || (res.ok ? 'Real WAV synthesized' : res.error)}</div>
        </div>
      )}
    </div>
  )
}
