import React, { useEffect, useRef, useState } from 'react'
import { Copy, Mic, MicOff, Paperclip, Plus, RotateCcw, Send, Square, Trash2, Volume2, VolumeX } from 'lucide-react'
import { AyatState } from './AyatCore3D'

interface Props {
  hasToken: boolean
  authHeaders: () => HeadersInit
  onStateChange: (s: AyatState) => void
  onAudioLevel: (level: number) => void
  onError: (msg: string) => void
  voiceStyle: string
  voiceSpeed: number
  preferredVoice: string
}

export const ConversationPanel: React.FC<Props> = ({
  hasToken,
  authHeaders,
  onStateChange,
  onAudioLevel,
  onError,
  voiceStyle,
  voiceSpeed,
  preferredVoice,
}) => {
  const [conversations, setConversations] = useState<any[]>([])
  const [convId, setConvId] = useState<string>('default')
  const [messages, setMessages] = useState<any[]>([])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const [autoSpeak, setAutoSpeak] = useState(true)
  const [micActive, setMicActive] = useState(false)
  const [speechLang, setSpeechLang] = useState<'hi-IN' | 'ur-IN' | 'en-IN'>('hi-IN')
  const [liveTranscript, setLiveTranscript] = useState('')
  const [lastMeta, setLastMeta] = useState<any>(null)
  const [searchTerm, setSearchTerm] = useState('')
  const [uploadStatus, setUploadStatus] = useState('')

  const audioRef = useRef<HTMLAudioElement | null>(null)
  const rafRef = useRef<number | null>(null)
  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const audioChunksRef = useRef<Blob[]>([])
  const scrollRef = useRef<HTMLDivElement | null>(null)
  const fileInputRef = useRef<HTMLInputElement | null>(null)
  const micStreamRef = useRef<MediaStream | null>(null)
  const micCtxRef = useRef<AudioContext | null>(null)
  const micRafRef = useRef<number | null>(null)

  const stopMicMeter = () => {
    if (micRafRef.current) {
      cancelAnimationFrame(micRafRef.current)
      micRafRef.current = null
    }
    if (micStreamRef.current) {
      micStreamRef.current.getTracks().forEach((t) => t.stop())
      micStreamRef.current = null
    }
    if (micCtxRef.current) {
      micCtxRef.current.close().catch(() => {})
      micCtxRef.current = null
    }
    onAudioLevel(0)
  }

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    setUploadStatus(`Uploading ${file.name}...`)
    try {
      const fd = new FormData()
      fd.append('file', file)
      const headers = new Headers(authHeaders())
      headers.delete('Content-Type')
      const r = await fetch('/api/upload', { method: 'POST', headers, body: fd })
      if (!r.ok) throw new Error(`Upload HTTP ${r.status}`)
      const d = await r.json()
      setUploadStatus(`Attached: ${d.filename || file.name}`)
      setInput((prev) => (prev ? `${prev} [Attached: ${d.filename || file.name}]` : `Analyze attached file: ${d.filename || file.name}`))
    } catch (err: any) {
      setUploadStatus('')
      onError(err.message || 'File upload failed')
    } finally {
      e.target.value = ''
    }
  }

  const retryLastUserMessage = (idx: number) => {
    for (let i = idx - 1; i >= 0; i--) {
      if (messages[i]?.role === 'user' && messages[i]?.content) {
        sendMessage(messages[i].content)
        return
      }
    }
  }

  const loadConversations = async () => {
    try {
      const r = await fetch('/api/conversations', { headers: authHeaders() })
      if (r.ok) {
        const d = await r.json()
        setConversations(d.conversations || [])
      }
    } catch {}
  }

  const loadMessages = async (cid: string) => {
    try {
      const r = await fetch(`/api/conversations/${encodeURIComponent(cid)}`, { headers: authHeaders() })
      if (r.ok) {
        const d = await r.json()
        setMessages(d.messages || [])
      }
    } catch {}
  }

  useEffect(() => {
    if (hasToken) {
      loadConversations()
      loadMessages(convId)
    }
    return () => stopAudioPlayback()
  }, [hasToken])

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight
    }
  }, [messages, liveTranscript])

  const stopAudioPlayback = () => {
    if (rafRef.current) {
      cancelAnimationFrame(rafRef.current)
      rafRef.current = null
    }
    if (audioRef.current) {
      audioRef.current.pause()
      audioRef.current.src = ''
      audioRef.current = null
    }
    onAudioLevel(0)
  }

  const interruptAyat = () => {
    stopAudioPlayback()
    onStateChange('interrupted')
    setTimeout(() => onStateChange('idle'), 900)
  }

  const playSynthesizedAudio = async (text: string, emotion: string) => {
    stopAudioPlayback()
    onStateChange('responding')
    try {
      const r = await fetch('/api/voice/synthesize', {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify({
          text,
          preferred_voice: preferredVoice,
          style: voiceStyle,
          emotion,
          speed: voiceSpeed,
        }),
      })
      if (!r.ok) {
        onStateChange('idle')
        return
      }
      const d = await r.json()
      if (!d.ok || !d.audio_b64) {
        onStateChange('idle')
        return
      }
      const audio = new Audio(`data:audio/wav;base64,${d.audio_b64}`)
      audioRef.current = audio

      // Real-time WebAudio analyser for lip-sync amplitude
      try {
        const Ctx = window.AudioContext || (window as any).webkitAudioContext
        const ctx = new Ctx()
        const src = ctx.createMediaElementSource(audio)
        const analyser = ctx.createAnalyser()
        analyser.fftSize = 64
        src.connect(analyser)
        analyser.connect(ctx.destination)
        const buf = new Uint8Array(analyser.frequencyBinCount)
        const tick = () => {
          if (!audioRef.current || audioRef.current.paused || audioRef.current.ended) {
            onAudioLevel(0)
            return
          }
          analyser.getByteFrequencyData(buf)
          const avg = buf.reduce((a, b) => a + b, 0) / Math.max(1, buf.length)
          onAudioLevel(Math.min(1, avg / 110))
          rafRef.current = requestAnimationFrame(tick)
        }
        onStateChange('speaking')
        await audio.play()
        rafRef.current = requestAnimationFrame(tick)
      } catch {
        onStateChange('speaking')
        await audio.play()
      }

      audio.onended = () => {
        stopAudioPlayback()
        onStateChange('calm')
        setTimeout(() => onStateChange('idle'), 1200)
      }
    } catch {
      onStateChange('idle')
    }
  }

  const sendMessage = async (overrideText?: string) => {
    const text = (overrideText ?? input).trim()
    if (!text || sending) return
    if (!overrideText) setInput('')
    setSending(true)
    onError('')
    stopAudioPlayback()
    onStateChange('thinking')

    const optimistic = { id: `tmp_${Date.now()}`, role: 'user', content: text, created_at: Date.now() / 1000 }
    setMessages((prev) => [...prev, optimistic])

    try {
      const r = await fetch('/api/chat', {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify({ message: text, conversation_id: convId }),
      })
      if (!r.ok) throw new Error(`Chat HTTP ${r.status} — sign in or paste bearer token in Settings`)
      const d = await r.json()
      setLastMeta(d)
      await loadMessages(convId)
      await loadConversations()

      const emo = d.emotion?.emotion || 'calm'
      if (autoSpeak && d.reply) {
        await playSynthesizedAudio(d.reply, emo)
      } else {
        onStateChange(emo === 'happy' ? 'happy' : emo === 'sad' ? 'concerned' : 'calm')
        setTimeout(() => onStateChange('idle'), 1500)
      }
    } catch (e: any) {
      onError(e.message)
      onStateChange('error')
    } finally {
      setSending(false)
    }
  }

  const stopMic = () => {
    const recorder = mediaRecorderRef.current
    if (recorder && recorder.state !== 'inactive') {
      try {
        recorder.stop()
      } catch {}
    } else {
      stopMicMeter()
      setMicActive(false)
      setLiveTranscript('')
      onStateChange('idle')
    }
  }

  const blobToDataUrl = (blob: Blob): Promise<string> =>
    new Promise((resolve, reject) => {
      const reader = new FileReader()
      reader.onloadend = () => resolve(String(reader.result || ''))
      reader.onerror = () => reject(new Error('Could not read recorded microphone audio'))
      reader.readAsDataURL(blob)
    })

  const toggleMic = async () => {
    if (micActive) {
      stopMic()
      return
    }
    stopAudioPlayback()
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') {
      onError('Microphone capture requires MediaRecorder + getUserMedia in this browser. You can type or use Voice Studio.')
      return
    }

    try {
      const savedMic = localStorage.getItem('ayat_mic_device_id') || ''
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          deviceId: savedMic ? { exact: savedMic } : undefined,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      })
      micStreamRef.current = stream

      const AudioCtx = window.AudioContext || (window as any).webkitAudioContext
      const ctx = new AudioCtx()
      micCtxRef.current = ctx
      const source = ctx.createMediaStreamSource(stream)
      const analyser = ctx.createAnalyser()
      analyser.fftSize = 1024
      source.connect(analyser)
      const samples = new Uint8Array(analyser.fftSize)

      const mimeType = ['audio/webm;codecs=opus', 'audio/webm', 'audio/ogg;codecs=opus']
        .find((t) => MediaRecorder.isTypeSupported(t)) || ''
      const recorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream)
      mediaRecorderRef.current = recorder
      audioChunksRef.current = []

      let speechStartedAt = 0
      let lastSpeechAt = 0
      const recordingStartedAt = performance.now()

      const transcribeBlob = async (blob: Blob) => {
        stopMicMeter()
        setMicActive(false)
        if (!blob.size) {
          setLiveTranscript('')
          onStateChange('idle')
          return
        }
        setLiveTranscript('Understanding speech…')
        onStateChange('thinking')
        try {
          const audioB64 = await blobToDataUrl(blob)
          const response = await fetch('/api/voice/transcribe', {
            method: 'POST',
            headers: authHeaders(),
            body: JSON.stringify({ audio_b64: audioB64, language: speechLang }),
          })
          if (!response.ok) throw new Error(`Speech recognition HTTP ${response.status}`)
          const result = await response.json()
          const transcript = String(result.text || '').trim()
          if (!result.ok || !transcript) {
            throw new Error(result.error || 'No clear speech detected. Please repeat the unclear part.')
          }
          setLiveTranscript('')
          await sendMessage(transcript)
        } catch (error: any) {
          setLiveTranscript('')
          onStateChange('idle')
          onError(error?.message || 'Speech recognition failed. Please try again.')
        }
      }

      recorder.ondataavailable = (event) => {
        if (event.data && event.data.size > 0) audioChunksRef.current.push(event.data)
      }
      recorder.onstop = () => {
        const blob = new Blob(audioChunksRef.current, { type: recorder.mimeType || 'audio/webm' })
        audioChunksRef.current = []
        void transcribeBlob(blob)
      }
      recorder.onerror = () => {
        stopMicMeter()
        setMicActive(false)
        onStateChange('idle')
        onError('Microphone recording failed. Check the selected input device and browser permission.')
      }

      recorder.start(250)
      setMicActive(true)
      setLiveTranscript('Listening… speak naturally in Hindi, Hinglish, Urdu or English')
      onStateChange('listening')

      const monitor = () => {
        if (recorder.state !== 'recording') return
        analyser.getByteTimeDomainData(samples)
        let sum = 0
        for (let i = 0; i < samples.length; i++) {
          const v = (samples[i] - 128) / 128
          sum += v * v
        }
        const rms = Math.sqrt(sum / samples.length)
        onAudioLevel(Math.min(1, rms * 12))
        const now = performance.now()
        if (rms > 0.008) {
          if (!speechStartedAt) speechStartedAt = now
          lastSpeechAt = now
        }
        if ((speechStartedAt && now - lastSpeechAt > 900 && now - speechStartedAt > 350) ||
            now - recordingStartedAt > 30000) {
          recorder.stop()
          return
        }
        micRafRef.current = requestAnimationFrame(monitor)
      }
      micRafRef.current = requestAnimationFrame(monitor)
    } catch (error: any) {
      stopMicMeter()
      setMicActive(false)
      onStateChange('idle')
      onError(error?.name === 'NotAllowedError'
        ? 'Microphone permission was denied. Allow microphone access for this AYAT site.'
        : (error?.message || 'Could not start the microphone. Check your input device.'))
    }
  }

  const startNewConversation = async () => {
    try {
      const r = await fetch('/api/conversations', {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify({ title: 'New Conversation' }),
      })
      if (r.ok) {
        const c = await r.json()
        setConvId(c.id)
        setMessages([])
        await loadConversations()
      }
    } catch {}
  }

  const removeConversation = async (id: string) => {
    try {
      await fetch(`/api/conversations/${encodeURIComponent(id)}`, { method: 'DELETE', headers: authHeaders() })
      if (id === convId) {
        setConvId('default')
        loadMessages('default')
      }
      loadConversations()
    } catch {}
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', gap: 10 }}>
      {/* Top Session Bar */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8, flexWrap: 'wrap' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          <select
            aria-label="Microphone Language"
            value={speechLang}
            onChange={(e) => setSpeechLang(e.target.value as any)}
            style={{ padding: '5px 8px', borderRadius: 6, background: '#171A1E', color: '#38B889', border: '1px solid rgba(56,184,137,0.35)', fontSize: 11 }}
          >
            <option value="hi-IN">Mic: Hindi/Hinglish (hi-IN)</option>
            <option value="ur-IN">Mic: Urdu (ur-IN)</option>
            <option value="en-IN">Mic: English (en-IN)</option>
          </select>
          <select
            aria-label="Conversation Session"
            value={convId}
            onChange={(e) => {
              setConvId(e.target.value)
              loadMessages(e.target.value)
            }}
            style={{ padding: '5px 8px', borderRadius: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)', fontSize: 12 }}
          >
            <option value="default">Default Session</option>
            {conversations.filter((c) => c.id !== 'default').map((c) => (
              <option key={c.id} value={c.id}>{c.title}</option>
            ))}
          </select>
          <button onClick={startNewConversation} title="New Conversation" style={{ padding: '5px 8px', borderRadius: 6, background: '#171A1E', color: '#C5A46D', border: '1px solid rgba(197,164,109,0.3)', cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4, fontSize: 11 }}>
            <Plus size={13} /> New
          </button>
          {convId !== 'default' && (
            <button onClick={() => removeConversation(convId)} title="Delete Conversation" style={{ padding: '5px 8px', borderRadius: 6, background: '#171A1E', color: '#D9534F', border: '1px solid rgba(217,83,79,0.35)', cursor: 'pointer' }}>
              <Trash2 size={13} />
            </button>
          )}
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          <button
            onClick={() => setAutoSpeak((v) => !v)}
            style={{ padding: '5px 9px', borderRadius: 6, background: autoSpeak ? '#103B36' : '#171A1E', color: autoSpeak ? '#38B889' : '#8E9994', border: '1px solid rgba(197,164,109,0.3)', cursor: 'pointer', fontSize: 11, display: 'inline-flex', alignItems: 'center', gap: 4 }}
          >
            {autoSpeak ? <Volume2 size={13} /> : <VolumeX size={13} />} {autoSpeak ? 'Voice On' : 'Muted'}
          </button>
          <button
            onClick={interruptAyat}
            title="Interrupt / Stop Speaking"
            style={{ padding: '5px 9px', borderRadius: 6, background: '#171A1E', color: '#E09F3E', border: '1px solid rgba(224,159,62,0.4)', cursor: 'pointer', fontSize: 11, display: 'inline-flex', alignItems: 'center', gap: 4 }}
          >
            <Square size={11} /> Stop
          </button>
        </div>
      </div>

      {/* Quick Commands */}
      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
        {[
          'Assalamu Alaikum AYAT!',
          'Aaj ki Hijri tareekh aur Qibla kya hai?',
          'Mere baare mein tumhe kya yaad hai?',
        ].map((q) => (
          <button
            key={q}
            onClick={() => sendMessage(q)}
            style={{ fontSize: 11, padding: '4px 8px', borderRadius: 99, background: '#171A1E', color: '#C7C0B0', border: '1px solid rgba(197,164,109,0.25)', cursor: 'pointer' }}
          >
            {q}
          </button>
        ))}
      </div>

      {/* Messages Feed */}
      {messages.length > 2 && (
        <input
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          aria-label="Filter conversation messages"
          placeholder="Search messages in this session..."
          style={{ padding: '6px 10px', borderRadius: 7, background: 'rgba(14,34,31,0.75)', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.22)', fontSize: 11 }}
        />
      )}
      <div ref={scrollRef} style={{ flex: 1, minHeight: 220, maxHeight: 350, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 10, padding: 12, background: 'rgba(10, 22, 20, 0.72)', borderRadius: 10, border: '1px solid rgba(197,164,109,0.22)' }}>
        {messages.length === 0 && (
          <div className="ayat-welcome-card">
            <div style={{ fontFamily: 'var(--ayat-font-display)', fontSize: 20, color: '#C5A46D', fontWeight: 700, marginBottom: 4 }}>
              Assalamu Alaikum, Tarik!
            </div>
            <div style={{ color: '#9DB5AE', fontSize: 12, lineHeight: 1.5 }}>
              Kaise ho? Type a message, attach a file, or tap the microphone to speak in Hindi, Urdu, Hinglish, or English.
            </div>
          </div>
        )}
        {messages
          .filter((m) => !searchTerm.trim() || String(m.content || '').toLowerCase().includes(searchTerm.trim().toLowerCase()))
          .map((m, idx) => (
          <div
            key={m.id}
            style={{
              alignSelf: m.role === 'user' ? 'flex-end' : 'flex-start',
              maxWidth: '86%',
              padding: '10px 13px',
              borderRadius: 12,
              background: m.role === 'user' ? 'rgba(16, 59, 54, 0.85)' : 'rgba(18, 38, 34, 0.9)',
              border: `1px solid ${m.role === 'user' ? 'rgba(56,184,137,0.45)' : 'rgba(197,164,109,0.32)'}`,
              fontSize: 13,
              lineHeight: 1.55,
            }}
          >
            <div style={{ fontSize: 10, color: '#C5A46D', marginBottom: 4, fontWeight: 700, letterSpacing: 0.6 }}>
              {m.role === 'user' ? 'TARIK' : 'AYAT'}
              {m.language ? ` · ${m.language}` : ''}
              {m.emotion && m.role === 'assistant' ? ` · ${m.emotion}` : ''}
              {m.latency_ms ? ` · ${m.latency_ms}ms` : ''}
            </div>
            <div style={{ whiteSpace: 'pre-wrap' }}>{m.content}</div>
            {m.role === 'assistant' && (
              <div className="ayat-msg-actions">
                <button onClick={() => navigator.clipboard?.writeText(String(m.content || ''))} title="Copy reply">
                  <Copy size={11} /> Copy
                </button>
                <button onClick={() => playSynthesizedAudio(String(m.content || ''), m.emotion || 'calm')} title="Speak aloud">
                  <Volume2 size={11} /> Speak
                </button>
                <button onClick={() => retryLastUserMessage(idx)} title="Regenerate response">
                  <RotateCcw size={11} /> Retry
                </button>
              </div>
            )}
          </div>
        ))}
        {liveTranscript && (
          <div style={{ alignSelf: 'flex-end', fontSize: 12, color: '#38B889', fontStyle: 'italic' }}>
            Listening: {liveTranscript}...
          </div>
        )}
      </div>

      {lastMeta && (
        <div style={{ fontSize: 10, color: '#8E9994', display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 6 }}>
          <span>Model: <b style={{ color: '#C5A46D' }}>{lastMeta.model_used}</b> ({lastMeta.provider_mode})</span>
          <span>Voice: <b style={{ color: '#38B889' }}>{lastMeta.voice?.voice_id}</b> · {lastMeta.voice?.status}</span>
        </div>
      )}

      {uploadStatus && (
        <div style={{ fontSize: 11, color: '#38B889' }}>{uploadStatus}</div>
      )}

      {/* Input Bar */}
      <div style={{ display: 'flex', gap: 8 }}>
        <input ref={fileInputRef} type="file" onChange={handleFileUpload} style={{ display: 'none' }} />
        <button
          onClick={() => fileInputRef.current?.click()}
          aria-label="Attach File"
          title="Attach File"
          style={{
            padding: '8px 10px',
            borderRadius: 8,
            border: '1px solid rgba(197,164,109,0.35)',
            background: '#171A1E',
            color: '#C5A46D',
            cursor: 'pointer',
            display: 'inline-flex',
            alignItems: 'center',
          }}
        >
          <Paperclip size={15} />
        </button>
        <button
          onClick={toggleMic}
          aria-label={micActive ? 'Stop Microphone' : 'Start Microphone'}
          style={{
            padding: '8px 12px',
            borderRadius: 8,
            border: '1px solid rgba(56,184,137,0.5)',
            background: micActive ? '#38B889' : '#171A1E',
            color: micActive ? '#171A1E' : '#38B889',
            cursor: 'pointer',
            display: 'inline-flex',
            alignItems: 'center',
            gap: 5,
            fontWeight: 700,
          }}
        >
          {micActive ? <Mic size={15} /> : <MicOff size={15} />}
        </button>
        <button
          onMouseDown={() => { if (!micActive) toggleMic() }}
          onMouseUp={() => { if (micActive) stopMic() }}
          onTouchStart={() => { if (!micActive) toggleMic() }}
          onTouchEnd={() => { if (micActive) stopMic() }}
          aria-label="Push to Talk"
          title="Hold to Talk (Release to send)"
          style={{
            padding: '8px 10px',
            borderRadius: 8,
            border: '1px solid rgba(197,164,109,0.35)',
            background: '#171A1E',
            color: '#C5A46D',
            cursor: 'pointer',
            fontSize: 11,
            fontWeight: 700,
            whiteSpace: 'nowrap',
          }}
        >
          PTT
        </button>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && sendMessage()}
          aria-label="Message AYAT"
          placeholder="Message AYAT in Hindi, Urdu, Hinglish, or English..."
          style={{ flex: 1, padding: '8px 12px', borderRadius: 8, border: '1px solid rgba(197,164,109,0.3)', background: '#171A1E', color: '#F7F2E7', fontSize: 13 }}
        />
        <button
          onClick={() => sendMessage()}
          disabled={sending}
          style={{ padding: '8px 14px', borderRadius: 8, border: 'none', background: '#C5A46D', color: '#171A1E', fontWeight: 700, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 5 }}
        >
          <Send size={14} /> {sending ? '...' : 'Send'}
        </button>
      </div>
    </div>
  )
}
