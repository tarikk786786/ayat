import React, { useEffect, useState } from 'react'
import { Home, Power, ShieldAlert, Sparkles } from 'lucide-react'

interface SmartHomeProps {
  authHeaders: () => HeadersInit
}

export const SmartHomeCenter: React.FC<SmartHomeProps> = ({ authHeaders }) => {
  const [data, setData] = useState<any>(null)
  const [voiceText, setVoiceText] = useState('')
  const [note, setNote] = useState('')
  const [tab, setTab] = useState<'devices' | 'protocols' | 'audit'>('devices')

  const hdrs = () => ({ ...(authHeaders() as Record<string, string>), 'Content-Type': 'application/json' })

  const load = async () => {
    try {
      const r = await fetch('/api/smarthome/status', { headers: authHeaders() })
      if (r.ok) setData(await r.json())
    } catch {}
  }

  useEffect(() => { load() }, [])

  const runVoice = async (e?: React.FormEvent) => {
    e?.preventDefault()
    if (!voiceText.trim()) return
    try {
      const r = await fetch('/api/smarthome/control', {
        method: 'POST',
        headers: hdrs(),
        body: JSON.stringify({ voice_text: voiceText, approved: false }),
      })
      const d = await r.json()
      setNote(d.message || `${d.intent}: ${d.affected ?? 0} affected`)
      load()
    } catch {}
  }

  const eStop = async () => {
    try {
      const r = await fetch('/api/smarthome/emergency-stop', { method: 'POST', headers: hdrs(), body: '{}' })
      if (r.ok) {
        setNote('Emergency stop executed: all automations paused.')
        load()
      }
    } catch {}
  }

  const toggleDev = async (dev: any) => {
    const svc = dev.state === 'on' ? 'turn_off' : 'turn_on'
    const r = await fetch('/api/smarthome/control', {
      method: 'POST',
      headers: hdrs(),
      body: JSON.stringify({ entity_id: dev.entity_id, service: svc, approved: false }),
    })
    const d = await r.json()
    setNote(d.message || `${dev.entity_id} -> ${d.new_state || d.status}`)
    load()
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 6 }}>
        <span style={{ fontSize: 11, color: '#C5A46D', fontWeight: 700 }}>
          <Home size={12} style={{ verticalAlign: 'middle', marginRight: 4 }} />
          Home Assistant: {data?.hub?.ha_configured ? data.hub.ha_url : 'UNCONFIGURED (Local Registry Mode)'}
        </span>
        <button onClick={eStop} style={{ fontSize: 11, padding: '4px 8px', background: '#D9534F', color: '#fff', border: 'none', borderRadius: 4, fontWeight: 700, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
          <ShieldAlert size={12} /> Emergency Stop
        </button>
      </div>

      <form onSubmit={runVoice} style={{ display: 'flex', gap: 6 }}>
        <input
          value={voiceText}
          onChange={(e) => setVoiceText(e.target.value)}
          placeholder='e.g. "AYAT bedroom ki light band karo" or "AC 24 degree pe set karo"'
          aria-label="Smart Home Voice Command"
          style={{ flex: 1, padding: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.35)', borderRadius: 4, fontSize: 12 }}
        />
        <button type="submit" style={{ padding: '6px 10px', background: '#C5A46D', color: '#171A1E', border: 'none', borderRadius: 4, fontWeight: 700, fontSize: 11, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
          <Sparkles size={12} /> Execute
        </button>
      </form>
      {note && <div style={{ fontSize: 11, color: '#38B889' }}>{note}</div>}

      <div style={{ display: 'flex', gap: 6 }}>
        {(['devices', 'protocols', 'audit'] as const).map((k) => (
          <button key={k} onClick={() => setTab(k)} style={{ fontSize: 11, padding: '4px 8px', borderRadius: 4, border: '1px solid rgba(197,164,109,0.35)', background: tab === k ? '#C5A46D' : '#171A1E', color: tab === k ? '#171A1E' : '#F7F2E7', fontWeight: 600, cursor: 'pointer', textTransform: 'capitalize' }}>
            {k}
          </button>
        ))}
      </div>

      {tab === 'devices' && (
        <div style={{ display: 'grid', gap: 6, maxHeight: 240, overflowY: 'auto' }}>
          {(data?.devices || []).length === 0 && (
            <div style={{ fontSize: 11, color: '#94A3B8', padding: 8, background: '#171A1E', borderRadius: 4 }}>
              No paired devices yet. Configure HA_URL/HA_TOKEN in .env or pair a device via /api/smarthome/device/pair.
            </div>
          )}
          {(data?.devices || []).map((d: any) => (
            <div key={d.entity_id} style={{ padding: 6, background: '#171A1E', borderRadius: 4, fontSize: 11, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span><b>{d.name}</b> ({d.room} · {d.protocol}) — <span style={{ color: '#38B889' }}>{d.state}</span></span>
              <button onClick={() => toggleDev(d)} style={{ fontSize: 10, padding: '3px 7px', background: '#103B36', color: '#F7F2E7', border: '1px solid #C5A46D', borderRadius: 4, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 3 }}>
                <Power size={11} /> Toggle
              </button>
            </div>
          ))}
        </div>
      )}

      {tab === 'protocols' && (
        <div style={{ display: 'grid', gap: 5, maxHeight: 240, overflowY: 'auto' }}>
          {(data?.protocols || []).map((p: any) => (
            <div key={p.id} style={{ padding: 6, background: '#171A1E', borderRadius: 4, fontSize: 11, display: 'flex', justifyContent: 'space-between' }}>
              <span><b>{p.name}</b> · {p.transport}</span>
              <span style={{ color: '#C5A46D' }}>{p.priority}</span>
            </div>
          ))}
        </div>
      )}

      {tab === 'audit' && (
        <div style={{ display: 'grid', gap: 4, maxHeight: 240, overflowY: 'auto' }}>
          {(data?.audit_logs || []).map((l: any, i: number) => (
            <div key={i} style={{ padding: 5, background: '#171A1E', borderRadius: 4, fontSize: 10 }}>
              <b>[{l.result}]</b> {l.entity_id} · {l.action} · {l.detail}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
