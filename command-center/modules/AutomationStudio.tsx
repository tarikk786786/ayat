import React, { useCallback, useEffect, useState } from 'react'
import { ReactFlow, addEdge, Background, Controls, MiniMap, Node, Edge, Connection, useNodesState, useEdgesState } from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import { Check, Play, Plus, Sparkles, Workflow } from 'lucide-react'
import { AyatClient } from '../services/ayatClient'

interface Props {
  client: AyatClient
  onError: (msg: string) => void
}

const INITIAL_NODES: Node[] = [
  { id: '1', type: 'input', position: { x: 40, y: 80 }, data: { label: 'Event Trigger: Schedule / Webhook' } },
  { id: '2', position: { x: 280, y: 80 }, data: { label: 'ORIN Agent: Analyze Context' } },
  { id: '3', position: { x: 520, y: 80 }, data: { label: 'Approval Gate (Sensitive)' } },
  { id: '4', type: 'output', position: { x: 760, y: 80 }, data: { label: 'Tool Action + Notify Tarik' } },
]

const INITIAL_EDGES: Edge[] = [
  { id: 'e1-2', source: '1', target: '2', animated: true },
  { id: 'e2-3', source: '2', target: '3' },
  { id: 'e3-4', source: '3', target: '4', animated: true },
]

export const AutomationStudio: React.FC<Props> = ({ client, onError }) => {
  const [nodes, setNodes, onNodesChange] = useNodesState(INITIAL_NODES)
  const [edges, setEdges, onEdgesChange] = useEdgesState(INITIAL_EDGES)
  const [prompt, setPrompt] = useState('')
  const [draftPending, setDraftPending] = useState(false)
  const [automations, setAutomations] = useState<any[]>([])

  const onConnect = useCallback((params: Connection) => setEdges((eds) => addEdge(params, eds)), [setEdges])

  const loadAutos = async () => {
    try {
      const d = await client.get('/api/automations')
      setAutomations(d.automations || [])
    } catch (e: any) {
      onError(e.message)
    }
  }

  useEffect(() => {
    loadAutos()
  }, [])

  const generateDraft = async () => {
    if (!prompt.trim()) return
    const d = await client.post('/api/cc/workflows/generate', { prompt })
    if (d.nodes && d.edges) {
      setNodes(d.nodes)
      setEdges(d.edges)
      setDraftPending(true)
    }
  }

  const approveAndSave = async () => {
    await client.post('/api/automations', {
      name: prompt.trim() || `Workflow ${automations.length + 1}`,
      trigger_type: 'workflow',
      schedule_or_event: 'on_demand',
      action: { nodes, edges },
    })
    setDraftPending(false)
    setPrompt('')
    loadAutos()
  }

  const addNode = (label: string) => {
    const id = `n_${Date.now()}`
    setNodes((nds) => [...nds, { id, position: { x: 140 + nds.length * 40, y: 180 }, data: { label } }])
  }

  return (
    <div style={{ display: 'grid', gap: 12 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 8 }}>
        <h3 style={{ margin: 0, fontSize: 16, color: 'var(--cc-gold)', display: 'flex', alignItems: 'center', gap: 6 }}>
          <Workflow size={16} /> Automation Studio (React Flow)
        </h3>
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
          {['Condition Node', 'Tool Action', 'Webhook', 'Delay (5s)'].map((lbl) => (
            <button key={lbl} onClick={() => addNode(lbl)} style={btnSec}><Plus size={11} /> {lbl}</button>
          ))}
        </div>
      </div>

      <div style={{ display: 'flex', gap: 6 }}>
        <input value={prompt} onChange={(e) => setPrompt(e.target.value)} placeholder="Describe workflow in natural language for AYAT to draft..." style={{ flex: 1, padding: 7, borderRadius: 6, border: '1px solid var(--cc-border)', background: 'var(--cc-bg)', color: 'var(--cc-text)', fontSize: 12 }} />
        <button onClick={generateDraft} style={btnPri}><Sparkles size={12} /> Draft with AYAT</button>
        <button onClick={approveAndSave} style={{ ...btnPri, background: '#38B889' }}><Check size={12} /> {draftPending ? 'Approve & Activate' : 'Save Workflow'}</button>
      </div>

      <div style={{ height: 320, borderRadius: 10, overflow: 'hidden', border: '1px solid var(--cc-border)', background: '#0F1517' }}>
        <ReactFlow nodes={nodes} edges={edges} onNodesChange={onNodesChange} onEdgesChange={onEdgesChange} onConnect={onConnect} fitView>
          <Background />
          <Controls />
          <MiniMap />
        </ReactFlow>
      </div>

      <div style={{ display: 'grid', gap: 6, maxHeight: 150, overflowY: 'auto' }}>
        {automations.map((a) => (
          <div key={a.id} style={{ padding: 8, borderRadius: 6, background: 'var(--cc-surface-alt)', border: '1px solid var(--cc-border)', fontSize: 11, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span><b>{a.name}</b> ({a.trigger_type})</span>
            <button onClick={() => client.post(`/api/automations/${encodeURIComponent(a.id)}/run`).then(loadAutos)} style={btnPri}><Play size={11} /> Run</button>
          </div>
        ))}
      </div>
    </div>
  )
}

const btnPri: React.CSSProperties = { padding: '6px 12px', borderRadius: 6, border: 'none', background: 'var(--cc-gold)', color: '#171A1E', fontWeight: 700, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 5, fontSize: 12 }
const btnSec: React.CSSProperties = { padding: '5px 8px', borderRadius: 6, border: '1px solid var(--cc-border)', background: 'var(--cc-surface-alt)', color: 'var(--cc-text)', cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4, fontSize: 11 }
