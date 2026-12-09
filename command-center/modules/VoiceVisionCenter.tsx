import React, { useEffect, useRef, useState } from 'react'
import { Camera, CameraOff, Mic, Volume2 } from 'lucide-react'
import { AyatClient } from '../services/ayatClient'

interface Props {
  client: AyatClient
  onError: (msg: string) => void
}

export const VoiceVisionCenter: React.FC<Props> = ({ client, onError }) => {
  const [vdiag, setVdiag] = useState<any>(null)
  const [cameras, setCameras] = useState<any[]>([])
  const [camActive, setCamActive] = useState(false)
  const [testText, setTestText] = useState('Assalamu Alaikum Tarik! Voice aur Vision center ready hai.')
  const [synthMeta, setSynthMeta] = useState<any>(null)
  const videoRef = useRef<HTMLVideoElement | null>(null)
  const streamRef = useRef<MediaStream | null>(null)

  useEffect(() => {
    Promise.all([client.get('/api/voice/diagnostics'), client.get('/api/cc/cameras')])
      .then(([v, c]) => {
        setVdiag(v)
        setCameras(c.cameras || [])
      })
      .catch((e) => onError(e.message))
    return () => stopCamera()
  }, [])

  const testSpeech = async () => {
    const res = await client.post('/api/voice/synthesize', { text: testText, style: 'warm', emotion: 'affectionate' })
    setSynthMeta(res)
    if (res.ok && res.audio_b64) {
      new Audio(`data:audio/wav;base64,${res.audio_b64}`).play()
    }
  }

  const toggleCamera = async () => {
    if (camActive) {
      stopCamera()
      return
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true })
      streamRef.current = stream
      if (videoRef.current) videoRef.current.srcObject = stream
      setCamActive(true)
    } catch (e: any) {
      onError(`Camera permission/device error: ${e.message}`)
    }
  }

  const stopCamera = () => {
    streamRef.current?.getTracks().forEach((t) => t.stop())
    streamRef.current = null
    setCamActive(false)
  }

  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(290px, 1fr))', gap: 14 }}>
      {/* Voice */}
      <div style={{ padding: 12, borderRadius: 10, background: 'var(--cc-surface-alt)', border: '1px solid var(--cc-border)', display: 'grid', gap: 10 }}>
        <b style={{ color: 'var(--cc-gold)', fontSize: 14, display: 'flex', alignItems: 'center', gap: 6 }}><Mic size={15} /> Voice Center (Divya / Zainab)</b>
        <div style={{ display: 'flex', gap: 6 }}>
          <input value={testText} onChange={(e) => setTestText(e.target.value)} style={{ flex: 1, padding: 7, borderRadius: 6, border: '1px solid var(--cc-border)', background: 'var(--cc-bg)', color: 'var(--cc-text)', fontSize: 12 }} />
          <button onClick={testSpeech} style={{ padding: '7px 12px', borderRadius: 6, border: 'none', background: 'var(--cc-gold)', color: '#171A1E', fontWeight: 700, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
            <Volume2 size={13} /> Speak
          </button>
        </div>
        {synthMeta && (
          <div style={{ fontSize: 11, padding: 8, borderRadius: 6, background: 'var(--cc-bg)' }}>
            Engine: <b>{synthMeta.engine}</b> · Speaker: {synthMeta.speaker} · {synthMeta.latency_ms}ms
          </div>
        )}
        {vdiag && (
          <div style={{ fontSize: 11, display: 'grid', gap: 4, color: 'var(--cc-muted)' }}>
            <div>VEXYL-TTS: <b style={{ color: vdiag.vexyl_tts?.online ? '#38B889' : '#D9A441' }}>{vdiag.vexyl_tts?.status}</b></div>
            <div>Audio Inputs: {vdiag.audio_devices?.input_count ?? 0} · Outputs: {vdiag.audio_devices?.output_count ?? 0}</div>
            <div>Input Device: {vdiag.audio_devices?.input_name}</div>
            <div>Output Device: {vdiag.audio_devices?.output_name}</div>
          </div>
        )}
      </div>

      {/* Vision (Explicit Opt-In) */}
      <div style={{ padding: 12, borderRadius: 10, background: 'var(--cc-surface-alt)', border: '1px solid var(--cc-border)', display: 'grid', gap: 10 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <b style={{ color: 'var(--cc-gold)', fontSize: 14, display: 'flex', alignItems: 'center', gap: 6 }}><Camera size={15} /> Vision Center (Explicit Opt-In)</b>
          <button onClick={toggleCamera} style={{ padding: '5px 10px', borderRadius: 6, border: 'none', background: camActive ? '#D9534F' : '#38B889', color: '#171A1E', fontWeight: 700, cursor: 'pointer', fontSize: 11, display: 'inline-flex', alignItems: 'center', gap: 4 }}>
            {camActive ? <CameraOff size={12} /> : <Camera size={12} />} {camActive ? 'Stop Camera' : 'Enable Camera'}
          </button>
        </div>
        {camActive && (
          <div style={{ fontSize: 11, color: '#38B889', fontWeight: 700 }}>LIVE CAMERA ACTIVE — Visible Indicator On</div>
        )}
        <video ref={videoRef} autoPlay muted playsInline style={{ width: '100%', maxHeight: 200, borderRadius: 8, background: '#0B0E10', display: camActive ? 'block' : 'none' }} />
        <div style={{ fontSize: 11, color: 'var(--cc-muted)' }}>
          Detected Host Cameras: {cameras.length ? cameras.map((c) => c.name).join(', ') : 'None detected or permission required'}
        </div>
      </div>
    </div>
  )
}
