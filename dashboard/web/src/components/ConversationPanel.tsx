import React, { useEffect, useRef, useState } from 'react'
import { Mic, MicOff, Plus, Send, Square, Trash2, Volume2, VolumeX } from 'lucide-react'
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
  const [liveTranscript, setLiveTranscript] = useState('')
  const [lastMeta, setLastMeta] = useState<any>(null)

  const audioRef = useRef<HTMLAudioElement | null>(null)
  const rafRef = useRef<number | null>(null)
  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const mediaStreamRef = useRef<MediaStream | null>(null)
  const audioContextRef = useRef<AudioContext | null>(null)
  const micRafRef = useRef<number | null>(null)
  const audioChunksRef = useRef<Blob[]>([])
  const scrollRef = useRef<HTMLDivElement | null>(null)
  const chatAbortRef = useRef<AbortController | null>(null)
  const speechAbortRef = useRef<AbortController | null>(null)
  const transcriptionAbortRef = useRef<AbortController | null>(null)
  // Monotonic generation: only the newest turn may update state or start playback.
  const turnGenerationRef = useRef(0)
  const activeTurnIdRef = useRef<string | null>(null)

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
    return () => {
      turnGenerationRef.current += 1
      if (activeTurnIdRef.current) {
        void fetch('/api/chat/cancel', { method: 'POST', headers: authHeaders(), body: JSON.stringify({ turn_id: activeTurnIdRef.current }), keepalive: true }).catch(() => {})
        activeTurnIdRef.current = null
      }
      chatAbortRef.current?.abort()
      speechAbortRef.current?.abort()
      transcriptionAbortRef.current?.abort()
      if (micRafRef.current !== null) cancelAnimationFrame(micRafRef.current)
      mediaRecorderRef.current?.state !== 'inactive' && mediaRecorderRef.current?.stop()
      mediaStreamRef.current?.getTracks().forEach((track) => track.stop())
      audioContextRef.current?.close().catch(() => {})
    }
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

  const cancelCurrentTurn = () => {
    // Invalidate first: any promise that resolves during abort is already stale.
    turnGenerationRef.current += 1
    if (activeTurnIdRef.current) {
      void fetch('/api/chat/cancel', { method: 'POST', headers: authHeaders(), body: JSON.stringify({ turn_id: activeTurnIdRef.current }), keepalive: true }).catch(() => {})
      activeTurnIdRef.current = null
    }
    chatAbortRef.current?.abort()
    chatAbortRef.current = null
    speechAbortRef.current?.abort()
    speechAbortRef.current = null
    transcriptionAbortRef.current?.abort()
    transcriptionAbortRef.current = null
    if (micRafRef.current !== null) {
      cancelAnimationFrame(micRafRef.current)
      micRafRef.current = null
    }
    const recorder = mediaRecorderRef.current
    if (recorder && recorder.state !== 'inactive') {
      try { recorder.stop() } catch {}
    }
    mediaStreamRef.current?.getTracks().forEach((track) => track.stop())
    mediaStreamRef.current = null
    audioContextRef.current?.close().catch(() => {})
    audioContextRef.current = null
    mediaRecorderRef.current = null
    setMicActive(false)
    setLiveTranscript('')
    stopAudioPlayback()
    setSending(false)
  }

  const interruptAyat = () => {
    cancelCurrentTurn()
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.stop()
    }
    onStateChange('interrupted')
    const interruptedGeneration = turnGenerationRef.current
    window.setTimeout(() => {
      if (turnGenerationRef.current === interruptedGeneration) onStateChange('idle')
    }, 900)
  }

  const playSynthesizedAudio = async (text: string, emotion: string, turnGeneration: number) => {
    speechAbortRef.current?.abort()
    const controller = new AbortController()
    speechAbortRef.current = controller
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
        signal: controller.signal,
      })
      if (controller.signal.aborted || turnGenerationRef.current !== turnGeneration) return
      if (!r.ok) {
        onStateChange('idle')
        return
      }
      const d = await r.json()
      if (controller.signal.aborted || turnGenerationRef.current !== turnGeneration) return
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
        if (turnGenerationRef.current !== turnGeneration) return
        stopAudioPlayback()
        onStateChange('calm')
        window.setTimeout(() => {
          if (turnGenerationRef.current === turnGeneration) onStateChange('idle')
        }, 1200)
      }
    } catch (error: any) {
      if (error?.name !== 'AbortError' && turnGenerationRef.current === turnGeneration) onStateChange('idle')
    } finally {
      if (speechAbortRef.current === controller) speechAbortRef.current = null
    }
  }

  const sendMessage = async (overrideText?: string) => {
    const text = (overrideText ?? input).trim()
    if (!text || sending) return
    const turnGeneration = ++turnGenerationRef.current
    const turnId = (typeof crypto !== 'undefined' && 'randomUUID' in crypto)
      ? crypto.randomUUID().replace(/-/g, '')
      : `ayat_${Date.now()}_${turnGeneration}`
    activeTurnIdRef.current = turnId
    if (!overrideText) setInput('')
    setSending(true)
    onError('')
    speechAbortRef.current?.abort()
    transcriptionAbortRef.current?.abort()
    transcriptionAbortRef.current = null
    const controller = new AbortController()
    chatAbortRef.current = controller
    stopAudioPlayback()
    onStateChange('thinking')

    const optimistic = { id: `tmp_${Date.now()}`, role: 'user', content: text, created_at: Date.now() / 1000 }
    setMessages((prev) => [...prev, optimistic])

    try {
      const r = await fetch('/api/chat', {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify({ message: text, conversation_id: convId, turn_id: turnId }),
        signal: controller.signal,
      })
      if (controller.signal.aborted || turnGenerationRef.current !== turnGeneration) return
      if (!r.ok) throw new Error(`Chat HTTP ${r.status} — sign in or paste bearer token in Settings`)
      const d = await r.json()
      if (controller.signal.aborted || turnGenerationRef.current !== turnGeneration) return
      setLastMeta(d)
      await loadMessages(convId)
      if (controller.signal.aborted || turnGenerationRef.current !== turnGeneration) return
      await loadConversations()
      if (controller.signal.aborted || turnGenerationRef.current !== turnGeneration) return

      const emo = d.emotion?.emotion || 'calm'
      if (autoSpeak && d.reply) {
        await playSynthesizedAudio(d.reply, emo, turnGeneration)
      } else {
        onStateChange(emo === 'happy' ? 'happy' : emo === 'sad' ? 'concerned' : 'calm')
        window.setTimeout(() => {
          if (turnGenerationRef.current === turnGeneration) onStateChange('idle')
        }, 1500)
      }
    } catch (e: any) {
      if (e?.name !== 'AbortError' && turnGenerationRef.current === turnGeneration) {
        onError(e.message)
        onStateChange('error')
      }
    } finally {
      if (chatAbortRef.current === controller) chatAbortRef.current = null
      if (activeTurnIdRef.current === turnId) activeTurnIdRef.current = null
      if (turnGenerationRef.current === turnGeneration) setSending(false)
    }
  }

  const toggleMic = async () => {
    if (micActive) {
      const recorder = mediaRecorderRef.current
      if (recorder && recorder.state !== 'inactive') recorder.stop()
      return
    }

    // Barge-in cancels pending chat/TTS requests as well as current playback.
    cancelCurrentTurn()
    const micGeneration = turnGenerationRef.current
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') {
      onError('This browser cannot capture microphone audio for multilingual recognition. Use the AYAT dashboard in current Chrome or Edge over HTTPS/localhost.')
      return
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          channelCount: 1,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      })
      if (turnGenerationRef.current !== micGeneration) {
        stream.getTracks().forEach((track) => track.stop())
        return
      }
      mediaStreamRef.current = stream
      const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
        ? 'audio/webm;codecs=opus'
        : (MediaRecorder.isTypeSupported('audio/webm') ? 'audio/webm' : '')
      const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined)
      mediaRecorderRef.current = recorder
      audioChunksRef.current = []

      const context = new AudioContext()
      audioContextRef.current = context
      await context.resume()
      if (turnGenerationRef.current !== micGeneration) {
        stream.getTracks().forEach((track) => track.stop())
        await context.close().catch(() => {})
        if (mediaStreamRef.current === stream) mediaStreamRef.current = null
        if (audioContextRef.current === context) audioContextRef.current = null
        return
      }
      const source = context.createMediaStreamSource(stream)
      const analyser = context.createAnalyser()
      analyser.fftSize = 2048
      source.connect(analyser)
      const samples = new Uint8Array(analyser.fftSize)
      let speechStartedAt = 0
      let lastSpeechAt = 0
      const recordingStartedAt = performance.now()

      const cleanupMic = () => {
        if (micRafRef.current !== null) {
          cancelAnimationFrame(micRafRef.current)
          micRafRef.current = null
        }
        mediaStreamRef.current?.getTracks().forEach((track) => track.stop())
        mediaStreamRef.current = null
        audioContextRef.current?.close().catch(() => {})
        audioContextRef.current = null
        mediaRecorderRef.current = null
        onAudioLevel(0)
        setMicActive(false)
      }

      const transcribeBlob = async (blob: Blob) => {
        cleanupMic()
        if (turnGenerationRef.current !== micGeneration) return
        if (blob.size < 1200) {
          setLiveTranscript('')
          onStateChange('idle')
          onError('I could not hear a clear sentence. Please try again, a little closer to the microphone.')
          return
        }
        setLiveTranscript('Recognising Hinglish / Urdu…')
        onStateChange('thinking')
        const transcriptionController = new AbortController()
        transcriptionAbortRef.current = transcriptionController
        try {
          const dataUrl = await new Promise<string>((resolve, reject) => {
            const reader = new FileReader()
            reader.onload = () => resolve(String(reader.result || ''))
            reader.onerror = () => reject(new Error('Could not read microphone recording'))
            reader.readAsDataURL(blob)
          })
          const response = await fetch('/api/voice/transcribe', {
            method: 'POST',
            headers: authHeaders(),
            body: JSON.stringify({ audio_b64: dataUrl, language: 'auto' }),
            signal: transcriptionController.signal,
          })
          if (transcriptionController.signal.aborted || turnGenerationRef.current !== micGeneration) return
          if (!response.ok) throw new Error(`Speech recognition HTTP ${response.status}`)
          const result = await response.json()
          if (transcriptionController.signal.aborted || turnGenerationRef.current !== micGeneration) return
          const transcript = String(result.text || '').trim()
          if (!result.ok || !transcript) {
            throw new Error(result.error || 'No clear speech detected. Please repeat the unclear part.')
          }
          setLiveTranscript('')
          await sendMessage(transcript)
        } catch (error: any) {
          if (error?.name !== 'AbortError' && turnGenerationRef.current === micGeneration) {
            setLiveTranscript('')
            onStateChange('idle')
            onError(error?.message || 'Speech recognition failed. Please try again.')
          }
        } finally {
          if (transcriptionAbortRef.current === transcriptionController) transcriptionAbortRef.current = null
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
        cleanupMic()
        onStateChange('idle')
        onError('Microphone recording failed. Check the selected input device and browser permission.')
      }

      recorder.start(250)
      setMicActive(true)
      setLiveTranscript('Listening… speak naturally in Hinglish or Urdu')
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
        // End a turn only after speech has started and then remained quiet.
        // A hard cap prevents a forgotten open microphone from recording forever.
        if ((speechStartedAt && now - lastSpeechAt > 900 && now - speechStartedAt > 350) ||
            now - recordingStartedAt > 30000) {
          recorder.stop()
          return
        }
        micRafRef.current = requestAnimationFrame(monitor)
      }
      micRafRef.current = requestAnimationFrame(monitor)
    } catch (error: any) {
      mediaStreamRef.current?.getTracks().forEach((track) => track.stop())
      mediaStreamRef.current = null
      audioContextRef.current?.close().catch(() => {})
      audioContextRef.current = null
      setMicActive(false)
      if (turnGenerationRef.current === micGeneration) {
        onStateChange('idle')
        onError(error?.name === 'NotAllowedError'
          ? 'Microphone permission was denied. Allow microphone access for this AYAT site.'
          : (error?.message || 'Could not start the microphone. Check your input device.'))
      }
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
      <div ref={scrollRef} style={{ flex: 1, minHeight: 210, maxHeight: 340, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 8, padding: 10, background: '#171A1E', borderRadius: 8, border: '1px solid rgba(197,164,109,0.2)' }}>
        {messages.length === 0 && (
          <div style={{ color: '#8E9994', fontSize: 12, textAlign: 'center', margin: 'auto' }}>
            Assalamu Alaikum, Tarik! Start a conversation by typing or using the microphone.
          </div>
        )}
        {messages.map((m) => (
          <div
            key={m.id}
            style={{
              alignSelf: m.role === 'user' ? 'flex-end' : 'flex-start',
              maxWidth: '84%',
              padding: '8px 12px',
              borderRadius: 10,
              background: m.role === 'user' ? '#103B36' : '#122422',
              border: `1px solid ${m.role === 'user' ? 'rgba(56,184,137,0.45)' : 'rgba(197,164,109,0.3)'}`,
              fontSize: 13,
              lineHeight: 1.5,
            }}
          >
            <div style={{ fontSize: 10, color: '#C5A46D', marginBottom: 3, fontWeight: 700 }}>
              {m.role === 'user' ? 'TARIK' : 'AYAT'}
              {m.language ? ` · ${m.language}` : ''}
              {m.emotion && m.role === 'assistant' ? ` · ${m.emotion}` : ''}
              {m.latency_ms ? ` · ${m.latency_ms}ms` : ''}
            </div>
            <div>{m.content}</div>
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

      {/* Input Bar */}
      <div style={{ display: 'flex', gap: 8 }}>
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
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && sendMessage()}
          placeholder="Message AYAT in Hinglish or Urdu..."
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
