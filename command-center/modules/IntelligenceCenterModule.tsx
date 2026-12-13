import React, { useEffect, useState } from 'react'
import { Brain, Check, Play, Sparkles } from 'lucide-react'
import { AyatClient } from '../services/ayatClient'

interface Props {
  client: AyatClient
  onError: (msg: string) => void
}

export const IntelligenceCenterModule: React.FC<Props> = ({ client, onError }) => {
  const [evalData, setEvalData] = useState<any>(null)
  const [taskInput, setTaskInput] = useState('')
  const [planOut, setPlanOut] = useState<any>(null)
  const [learnName, setLearnName] = useState('')
  const [learnPurpose, setLearnPurpose] = useState('')

  const load = async () => {
    try {
      setEvalData(await client.get('/api/intelligence/eval'))
    } catch (e: any) {
      onError(e.message)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const runPlan = async () => {
    if (!taskInput.trim()) return
    const res = await client.post('/api/intelligence/plan', { task: taskInput })
    setPlanOut(res)
    load()
  }

  const draftSkill = async () => {
    if (!learnName.trim() || !learnPurpose.trim()) return
    await client.post('/api/intelligence/learn', {
      name: learnName,
      purpose: learnPurpose,
      triggers: [learnName.toLowerCase()],
      steps: ['Retrieve relevant context', 'Invoke verified tools', 'Verify output & summarize in AYAT voice'],
      tools: ['system_telemetry'],
    })
    setLearnName('')
    setLearnPurpose('')
    load()
  }

  return (
    <div style={{ display: 'grid', gap: 14 }}>
      <h2 style={{ margin: 0, fontSize: 17, color: 'var(--cc-gold)', display: 'flex', alignItems: 'center', gap: 8 }}>
        <Brain size={17} /> Intelligence Brain, Self-Learning Skills &amp; Evaluation
      </h2>

      {/* Smart Tool & Skill Planner */}
      <div style={{ display: 'flex', gap: 8 }}>
        <input value={taskInput} onChange={(e) => setTaskInput(e.target.value)} placeholder="Test progressive skill & smart tool selection for a task..." style={{ flex: 1, padding: 8, borderRadius: 8, border: '1px solid var(--cc-border)', background: 'var(--cc-bg)', color: 'var(--cc-text)', fontSize: 12 }} />
        <button onClick={runPlan} style={{ padding: '8px 14px', borderRadius: 8, border: 'none', background: 'var(--cc-gold)', color: '#171A1E', fontWeight: 700, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 5 }}>
          <Play size={13} /> Plan &amp; Select Tools
        </button>
      </div>

      {planOut && (
        <div style={{ padding: 10, borderRadius: 8, background: 'var(--cc-surface-alt)', border: '1px solid var(--cc-border)', fontSize: 12, display: 'grid', gap: 4 }}>
          <div><b>AYAT ({planOut.worker?.name}):</b> {planOut.ayat_message}</div>
          <div style={{ fontSize: 11, color: '#38B889' }}>Selected Tools ({planOut.selected_tools?.length}): {(planOut.selected_tools || []).map((t: any) => t.name).join(', ')}</div>
        </div>
      )}

      {/* Self-Learning Skill Draft */}
      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
        <input value={learnName} onChange={(e) => setLearnName(e.target.value)} placeholder="Learned skill name..." style={{ padding: 7, borderRadius: 6, border: '1px solid var(--cc-border)', background: 'var(--cc-bg)', color: 'var(--cc-text)', fontSize: 12 }} />
        <input value={learnPurpose} onChange={(e) => setLearnPurpose(e.target.value)} placeholder="Reusable procedure / purpose..." style={{ flex: 1, padding: 7, borderRadius: 6, border: '1px solid var(--cc-border)', background: 'var(--cc-bg)', color: 'var(--cc-text)', fontSize: 12 }} />
        <button onClick={draftSkill} style={{ padding: '7px 12px', borderRadius: 6, border: 'none', background: '#38B889', color: '#171A1E', fontWeight: 700, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 5, fontSize: 12 }}>
          <Sparkles size={13} /> Stage Learned Skill
        </button>
      </div>

      {evalData && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: 10 }}>
          <div style={{ padding: 10, borderRadius: 8, background: 'var(--cc-surface-alt)', border: '1px solid var(--cc-border)', fontSize: 12 }}>
            <b style={{ color: 'var(--cc-gold)' }}>Evaluation Metrics</b>
            <div>Total Plans: {evalData.metrics?.total_plans} · Completion: {evalData.metrics?.completion_rate}%</div>
            <div>Avg Latency: {evalData.metrics?.avg_latency_ms}ms · Approved Learned: {evalData.metrics?.approved_learned_skills}</div>
            <div style={{ marginTop: 6, fontSize: 11, color: 'var(--cc-muted)' }}>
              Specialist Workers ({evalData.workers?.length}): {(evalData.workers || []).map((w: any) => w.name).join(', ')}
            </div>
          </div>

          <div style={{ padding: 10, borderRadius: 8, background: 'var(--cc-surface-alt)', border: '1px solid var(--cc-border)', fontSize: 11, display: 'grid', gap: 6, maxHeight: 200, overflowY: 'auto' }}>
            <b style={{ color: 'var(--cc-gold)' }}>Learning History &amp; Staged Drafts</b>
            {(evalData.learning_drafts || []).map((d: any) => (
              <div key={d.id} style={{ padding: 6, borderRadius: 6, background: 'var(--cc-bg)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span><b>{d.title}</b> ({d.status})</span>
                {d.status === 'STAGED' && (
                  <button onClick={async () => { await client.post(`/api/intelligence/drafts/${d.id}/promote`); load() }} style={{ padding: '3px 8px', borderRadius: 4, border: 'none', background: '#38B889', color: '#171A1E', fontWeight: 700, cursor: 'pointer' }}>
                    <Check size={11} /> Approve
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
