import React, { useEffect, useState } from 'react'
import { Camera, Eye, Mic, ShieldAlert, Trash2 } from 'lucide-react'

interface PerceptionCenterProps {
  authHeaders: () => HeadersInit
}

export const PerceptionCenter: React.FC<PerceptionCenterProps> = ({ authHeaders }) => {
  const [data, setData] = useState<any>(null)
  const [tab, setTab] = useState<'controls' | 'timeline' | 'models' | 'privacy'>('controls')
  const [note, setNote] = useState('')

  const hdrs = () => ({ ...(authHeaders() as Record<string, string>), 'Content-Type': 'application/json' })

  const load = async () => {
    try {
      const r = await fetch('/api/perception/status', { headers: authHeaders() })
      if (r.ok) setData(await r.json())
    } catch {}
  }

  useEffect(() => { load() }, [])

  const updateControl = async (patch: Record<string, any>) => {
    const r = await fetch('/api/perception/controls', {
      method: 'POST',
      headers: hdrs(),
      body: JSON.stringify(patch),
    })
    if (r.ok) {
      setNote('Updated perception privacy controls.')
      load()
    }
  }

  const eStop = async () => {
    await fetch('/api/perception/emergency-stop', { method: 'POST', headers: hdrs(), body: '{}' })
    setNote('Emergency stop: Camera and Microphone disabled.')
    load()
  }

  const purge = async () => {
    const r = await fetch('/api/perception/purge', { method: 'POST', headers: hdrs(), body: '{}' })
    if (r.ok) {
      const d = await r.json()
      setNote(`Purged ${d.deleted} perception event(s).`)
      load()
    }
  }

  const ctrl = data?.controls || {}
  const hw = data?.hardware || {}

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 6 }}>
        <span style={{ fontSize: 11, color: '#C5A46D', fontWeight: 700 }}>
          <Eye size={12} style={{ verticalAlign: 'middle', marginRight: 4 }} />
          CAM: {ctrl.camera_enabled ? 'ACTIVE' : 'OFF'} · MIC: {ctrl.mic_enabled ? 'ACTIVE' : 'OFF'} · CPU {hw.cpu_percent ?? 0}% · RAM {hw.ram_percent ?? 0}%
        </span>
        <button onClick={eStop} style={{ fontSize: 11, padding: '4px 8px', background: '#D9534F', color: '#fff', border: 'none', borderRadius: 4, fontWeight: 700, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
          <ShieldAlert size={12} /> Stop Sensors
        </button>
      </div>

      {note && <div style={{ fontSize: 11, color: '#38B889' }}>{note}</div>}

      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
        {([
          ['controls', 'Live Vision & Audio'],
          ['timeline', 'Speaker & Event Timeline'],
          ['models', 'Model Manager'],
          ['privacy', 'Privacy & Retention'],
        ] as const).map(([k, label]) => (
          <button key={k} onClick={() => setTab(k)} style={{ fontSize: 11, padding: '4px 8px', borderRadius: 4, border: '1px solid rgba(197,164,109,0.35)', background: tab === k ? '#C5A46D' : '#171A1E', color: tab === k ? '#171A1E' : '#F7F2E7', fontWeight: 600, cursor: 'pointer' }}>
            {label}
          </button>
        ))}
      </div>

      {tab === 'controls' && (
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          <button onClick={() => updateControl({ camera_enabled: !ctrl.camera_enabled })} style={{ padding: '6px 12px', background: ctrl.camera_enabled ? '#38B889' : '#171A1E', color: ctrl.camera_enabled ? '#171A1E' : '#F7F2E7', border: '1px solid #C5A46D', borderRadius: 6, fontSize: 11, fontWeight: 700, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 5 }}>
            <Camera size={13} /> {ctrl.camera_enabled ? 'Disable Camera' : 'Enable Camera'}
          </button>
          <button onClick={() => updateControl({ mic_enabled: !ctrl.mic_enabled })} style={{ padding: '6px 12px', background: ctrl.mic_enabled ? '#38B889' : '#171A1E', color: ctrl.mic_enabled ? '#171A1E' : '#F7F2E7', border: '1px solid #C5A46D', borderRadius: 6, fontSize: 11, fontWeight: 700, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 5 }}>
            <Mic size={13} /> {ctrl.mic_enabled ? 'Disable Microphone' : 'Enable Microphone'}
          </button>
        </div>
      )}

      {tab === 'timeline' && (
        <div style={{ display: 'grid', gap: 5, maxHeight: 240, overflowY: 'auto' }}>
          {(data?.events || []).length === 0 && <div style={{ fontSize: 11, color: '#94A3B8', padding: 8, background: '#171A1E', borderRadius: 4 }}>No authorized perception events recorded yet.</div>}
          {(data?.events || []).map((ev: any) => (
            <div key={ev.id} style={{ padding: 6, background: '#171A1E', borderRadius: 4, fontSize: 11 }}>
              <b>[{ev.evidence_kind}]</b> {ev.speaker_id} ({Math.round(ev.confidence * 100)}% · {ev.uncertainty}) — {ev.summary}
            </div>
          ))}
        </div>
      )}

      {tab === 'models' && (
        <div style={{ display: 'grid', gap: 5, maxHeight: 240, overflowY: 'auto' }}>
          {(data?.models || []).map((m: any) => (
            <div key={m.id} style={{ padding: 6, background: '#171A1E', borderRadius: 4, fontSize: 11, display: 'flex', justifyContent: 'space-between', gap: 8 }}>
              <span><b>{m.id}</b> · {m.role} ({m.license})</span>
              <span style={{ color: m.installed ? '#38B889' : '#D9A441' }}>{m.installed ? 'INSTALLED' : 'NOT_INSTALLED'}</span>
            </div>
          ))}
        </div>
      )}

      {tab === 'privacy' && (
        <div style={{ display: 'grid', gap: 8 }}>
          <div style={{ fontSize: 11, color: '#CBD5E1' }}>
            Local-first processing enabled. Enrolled speaker profiles require explicit user consent. Current retention window: {ctrl.retention_hours ?? 24}h.
          </div>
          <button onClick={purge} style={{ justifySelf: 'start', padding: '6px 10px', background: '#171A1E', color: '#D9534F', border: '1px solid #D9534F', borderRadius: 6, fontSize: 11, fontWeight: 700, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
            <Trash2 size={12} /> Purge Stored Events
          </button>
        </div>
      )}
    </div>
  )
}
