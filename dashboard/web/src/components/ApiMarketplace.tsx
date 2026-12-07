import React, { useEffect, useState } from 'react'
import { CheckCircle2, Code2, Globe, Search, Star } from 'lucide-react'

interface ApiMarketplaceProps {
  authHeaders: () => HeadersInit
}

export const ApiMarketplace: React.FC<ApiMarketplaceProps> = ({ authHeaders }) => {
  const [q, setQ] = useState('')
  const [pricing, setPricing] = useState('')
  const [data, setData] = useState<any>(null)
  const [tpl, setTpl] = useState<{ python: string; typescript: string } | null>(null)

  const hdrs = () => ({ ...(authHeaders() as Record<string, string>), 'Content-Type': 'application/json' })

  const load = async (searchQ = q, tier = pricing) => {
    try {
      const r = await fetch(`/api/marketplace/search?q=${encodeURIComponent(searchQ)}&pricing=${encodeURIComponent(tier)}`, { headers: authHeaders() })
      if (r.ok) setData(await r.json())
    } catch {}
  }

  useEffect(() => { load() }, [])

  const toggleFav = async (apiId: string) => {
    await fetch('/api/marketplace/favorite', { method: 'POST', headers: hdrs(), body: JSON.stringify({ api_id: apiId }) })
    load()
  }

  const verifyApi = async (apiId: string) => {
    await fetch('/api/marketplace/verify', { method: 'POST', headers: hdrs(), body: JSON.stringify({ api_id: apiId }) })
    load()
  }

  const showTpl = async (apiId: string) => {
    const r = await fetch(`/api/marketplace/templates/${encodeURIComponent(apiId)}`, { headers: authHeaders() })
    if (r.ok) setTpl(await r.json())
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Search 7 indexed GitHub API catalogs..."
          aria-label="Search API Marketplace"
          style={{ flex: 1, padding: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.35)', borderRadius: 4, fontSize: 12 }}
        />
        <select value={pricing} onChange={(e) => { setPricing(e.target.value); load(q, e.target.value) }} style={{ padding: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.35)', borderRadius: 4, fontSize: 11 }}>
          <option value="">All Tiers</option>
          <option value="free_no_key">Free (No Key)</option>
          <option value="free_with_key">Free (API Key)</option>
          <option value="freemium">Freemium</option>
          <option value="paid">Paid</option>
        </select>
        <button onClick={() => load(q, pricing)} style={{ padding: '6px 10px', background: '#C5A46D', color: '#171A1E', border: 'none', borderRadius: 4, fontWeight: 700, fontSize: 11, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
          <Search size={12} /> Search
        </button>
      </div>

      <div style={{ display: 'grid', gap: 6, maxHeight: 240, overflowY: 'auto' }}>
        {(data?.items || []).map((a: any) => (
          <div key={a.api_id} style={{ padding: 7, background: '#171A1E', borderRadius: 4, fontSize: 11, display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
            <div>
              <div><Globe size={11} color="#C5A46D" style={{ verticalAlign: 'middle', marginRight: 4 }} /><b>{a.name}</b> · {a.category} · <span style={{ color: '#38B889' }}>{a.pricing_tier}</span></div>
              <div style={{ color: '#94A3B8', fontSize: 10 }}>{a.description} ({a.source_repo}) · Status: {a.verified_status}</div>
            </div>
            <div style={{ display: 'flex', gap: 4 }}>
              <button onClick={() => toggleFav(a.api_id)} aria-label={`Favorite ${a.name}`} style={{ padding: '2px 6px', background: 'transparent', color: a.favorite ? '#C5A46D' : '#94A3B8', border: '1px solid rgba(197,164,109,0.3)', borderRadius: 4, cursor: 'pointer' }}><Star size={11} /></button>
              <button onClick={() => verifyApi(a.api_id)} style={{ fontSize: 10, padding: '2px 6px', background: '#103B36', color: '#38B889', border: '1px solid #38B889', borderRadius: 4, cursor: 'pointer' }}><CheckCircle2 size={10} /> Check</button>
              <button onClick={() => showTpl(a.api_id)} style={{ fontSize: 10, padding: '2px 6px', background: '#171A1E', color: '#C5A46D', border: '1px solid #C5A46D', borderRadius: 4, cursor: 'pointer' }}><Code2 size={10} /> SDK</button>
            </div>
          </div>
        ))}
      </div>

      {tpl && (
        <pre style={{ margin: 0, padding: 8, background: '#0E1F1D', borderRadius: 6, fontSize: 10, color: '#F7F2E7', overflowX: 'auto' }}>
          {tpl.python + '\n' + tpl.typescript}
        </pre>
      )}
    </div>
  )
}
