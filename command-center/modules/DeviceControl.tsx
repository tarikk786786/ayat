import React, { useEffect, useState } from 'react'
import { Cpu, Home, RefreshCw, Smartphone } from 'lucide-react'
import { AyatClient } from '../services/ayatClient'

interface Props {
  client: AyatClient
  onError: (msg: string) => void
}

export const DeviceControl: React.FC<Props> = ({ client, onError }) => {
  const [sysDetails, setSysDetails] = useState<any>(null)
  const [devices, setDevices] = useState<any[]>([])
  const [smarthome, setSmarthome] = useState<any>(null)
  const [devName, setDevName] = useState('Tarik Android')

  const load = async () => {
    try {
      const [sys, dev, sh] = await Promise.all([
        client.get('/api/cc/system/details'),
        client.get('/api/devices'),
        client.get('/api/cc/smarthome'),
      ])
      setSysDetails(sys)
      setDevices(dev.devices || [])
      setSmarthome(sh)
    } catch (e: any) {
      onError(e.message)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const pairAndroid = async () => {
    await client.post('/api/devices/register', { name: devName, kind: 'Android' })
    load()
  }

  return (
    <div style={{ display: 'grid', gap: 14 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h3 style={{ margin: 0, fontSize: 16, color: 'var(--cc-gold)' }}>Device Control (Windows · Android · IoT)</h3>
        <button onClick={load} style={{ padding: '5px 10px', borderRadius: 6, border: '1px solid var(--cc-border)', background: 'var(--cc-surface-alt)', color: 'var(--cc-text)', cursor: 'pointer', fontSize: 11 }}><RefreshCw size={12} /> Refresh</button>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: 10 }}>
        {/* Windows Host */}
        <div style={boxStyle}>
          <b style={boxTitle}><Cpu size={13} /> Windows Host &amp; Processes</b>
          {sysDetails && (
            <div style={{ fontSize: 11, display: 'grid', gap: 4 }}>
              <div>Host: <b>{sysDetails.hostname}</b> · {sysDetails.platform}</div>
              <div>Battery: {sysDetails.power?.percent !== null ? `${sysDetails.power.percent}% (${sysDetails.power.plugged ? 'Plugged' : 'Battery'})` : 'AC / Desktop'}</div>
              <div>Interfaces: {(sysDetails.network_interfaces || []).map((n: any) => `${n.interface}: ${n.ips[0]}`).slice(0, 3).join(' · ')}</div>
              <div style={{ marginTop: 4, maxHeight: 130, overflowY: 'auto', display: 'grid', gap: 2 }}>
                {(sysDetails.top_processes || []).slice(0, 10).map((p: any) => (
                  <div key={p.pid} style={{ display: 'flex', justifyContent: 'space-between', padding: '2px 4px', background: 'var(--cc-bg)', borderRadius: 4 }}>
                    <span>{p.name} ({p.pid})</span>
                    <span style={{ color: 'var(--cc-gold)' }}>{p.mem_mb} MB</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Android Devices */}
        <div style={boxStyle}>
          <b style={boxTitle}><Smartphone size={13} /> Android &amp; Companion Devices</b>
          <div style={{ display: 'flex', gap: 6 }}>
            <input value={devName} onChange={(e) => setDevName(e.target.value)} style={{ flex: 1, padding: 6, borderRadius: 6, border: '1px solid var(--cc-border)', background: 'var(--cc-bg)', color: 'var(--cc-text)', fontSize: 12 }} />
            <button onClick={pairAndroid} style={{ padding: '6px 10px', borderRadius: 6, border: 'none', background: 'var(--cc-gold)', color: '#171A1E', fontWeight: 700, cursor: 'pointer', fontSize: 11 }}>Register</button>
          </div>
          <div style={{ display: 'grid', gap: 4, maxHeight: 160, overflowY: 'auto' }}>
            {devices.map((d) => (
              <div key={d.device_id} style={{ padding: 6, borderRadius: 6, background: 'var(--cc-bg)', fontSize: 11, display: 'flex', justifyContent: 'space-between' }}>
                <span>{d.name} ({d.kind})</span>
                <span style={{ color: d.status === 'CONNECTED' ? '#38B889' : '#D9534F' }}>{d.status}</span>
              </div>
            ))}
          </div>
        </div>

        {/* IoT & Smart Home */}
        <div style={boxStyle}>
          <b style={boxTitle}><Home size={13} /> IoT &amp; Smart Home Protocols</b>
          <div style={{ fontSize: 11, color: 'var(--cc-muted)' }}>
            Paired Devices: {(smarthome?.devices || []).length}
          </div>
          <div style={{ display: 'grid', gap: 4, maxHeight: 160, overflowY: 'auto' }}>
            {(smarthome?.protocols || []).map((pr: any) => (
              <div key={pr.id} style={{ padding: 6, borderRadius: 6, background: 'var(--cc-bg)', fontSize: 11 }}>
                <b>{pr.name}</b> · <span style={{ color: 'var(--cc-muted)' }}>{pr.transport}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}

const boxStyle: React.CSSProperties = { padding: 12, borderRadius: 10, background: 'var(--cc-surface-alt)', border: '1px solid var(--cc-border)', display: 'grid', gap: 8, alignContent: 'start' }
const boxTitle: React.CSSProperties = { fontSize: 12, color: 'var(--cc-gold)', display: 'flex', alignItems: 'center', gap: 6 }
