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
  const [alwaysListening, setAlwaysListening] = useState(false)
  const [micActive, setMicActive] = useState(false)
  const [liveTranscript, setLiveTranscript] = useState('')
  const [lastMeta, setLastMeta] = useState<any>(null)
  const alwaysListeningRef = useRef(false)
  const toggleMicRef = useRef<(() => Promise<void>) | null>(null)

  const audioRef = useRef<HTMLAudioElement | null>(null)
  const rafRef = useRef<number | null>(null)
  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const mediaStreamRef = useRef<MediaStream | null>(null)
  const audioContextRef = useRef<AudioContext | null>(null)
  const recognitionRef = useRef<any>(null)
  const micRafRef = useRef<number | null>(null)
  const audioChunksRef = useRef<Blob[]>([])
  const scrollRef = useRef<HTMLDivElement | null>(null)
  const webSpeechFinalRef = useRef('')

  const audioMimeFromFormat = (fmt?: string) => {
    const f = String(fmt || 'wav').toLowerCase()
    if (f.includes('mp3') || f.includes('mpeg')) return 'audio/mpeg'
    if (f.includes('ogg')) return 'audio/ogg'
    if (f.includes('webm')) return 'audio/webm'
    return 'audio/wav'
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
    return () => {
      stopAudioPlayback()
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
        onError(d.error || 'Voice engine produced no audio. Install edge-tts or set OPENAI_API_KEY.')
        onStateChange('idle')
        return
      }
      const audio = new Audio(`data:${audioMimeFromFormat(d.format)};base64,${d.audio_b64}`)
      audioRef.current = audio
      if (d.fallback && d.note) {
        // Soft note only — do not block playback.
        console.info('[AYAT voice]', d.engine, d.note)
      }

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

  const toggleMic = async () => {
    if (micActive) {
      alwaysListeningRef.current = false
      setAlwaysListening(false)
      try { recognitionRef.current?.stop?.() } catch {}
      const recorder = mediaRecorderRef.current
      if (recorder && recorder.state !== 'inactive') recorder.stop()
      return
    }

    // Barge-in: stop AYAT speaking immediately when Tarik activates mic.
    stopAudioPlayback()
    onError('')
    webSpeechFinalRef.current = ''

    const SpeechRec = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition
    const canWebSpeech = typeof SpeechRec === 'function'
    const canMedia = Boolean(navigator.mediaDevices?.getUserMedia) && typeof MediaRecorder !== 'undefined'
    if (!canWebSpeech && !canMedia) {
      onError('This browser cannot capture microphone audio. Use Chrome or Edge (AYAT.exe WebView2) over HTTPS/localhost.')
      return
    }

    const finishWithTranscript = async (transcript: string, engineNote: string) => {
      const text = transcript.trim()
      if (!text) return false
      setLiveTranscript(`${engineNote}: ${text}`)
      setMicActive(false)
      onAudioLevel(0)
      await sendMessage(text)
      setLiveTranscript('')
      if (alwaysListeningRef.current) {
        window.setTimeout(() => {
          if (alwaysListeningRef.current && !micActive) void toggleMicRef.current?.()
        }, 650)
      }
      return true
    }

    // Fast path: Chrome/Edge Web Speech (Google / system speech services) — works
    // even when local Whisper is missing. MediaRecorder+server is the backup.
    if (canWebSpeech) {
      try {
        const recognition = new SpeechRec()
        recognitionRef.current = recognition
        recognition.continuous = false
        recognition.interimResults = true
        recognition.maxAlternatives = 3
        // Prefer Hindi for Hinglish; fall back to Indian English on error.
        recognition.lang = 'hi-IN'
        let settled = false

        const stopAll = () => {
          try { recognition.stop() } catch {}
          recognitionRef.current = null
          if (micRafRef.current !== null) {
            cancelAnimationFrame(micRafRef.current)
            micRafRef.current = null
          }
          mediaStreamRef.current?.getTracks().forEach((t) => t.stop())
          mediaStreamRef.current = null
          audioContextRef.current?.close().catch(() => {})
          audioContextRef.current = null
          if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
            try { mediaRecorderRef.current.stop() } catch {}
          }
          mediaRecorderRef.current = null
          setMicActive(false)
          onAudioLevel(0)
        }

        recognition.onresult = (event: any) => {
          let interim = ''
          let finalText = webSpeechFinalRef.current
          for (let i = event.resultIndex; i < event.results.length; i++) {
            const piece = event.results[i][0]?.transcript || ''
            if (event.results[i].isFinal) finalText += `${piece} `
            else interim += piece
          }
          webSpeechFinalRef.current = finalText
          setLiveTranscript((finalText || interim || 'Listening…').trim())
        }

        recognition.onerror = (event: any) => {
          // network / language / no-speech → fall through to MediaRecorder path
          if (settled) return
          if (event?.error === 'not-allowed') {
            settled = true
            stopAll()
            onStateChange('idle')
            onError('Microphone permission was denied. Allow microphone access for AYAT.')
          }
        }

        recognition.onend = async () => {
          if (settled) return
          const text = webSpeechFinalRef.current.trim()
          if (text) {
            settled = true
            stopAll()
            await finishWithTranscript(text, 'Live listen')
            return
          }
          // No Web Speech transcript — if MediaRecorder is still running it will
          // submit the blob; otherwise report honestly.
          if (!mediaRecorderRef.current || mediaRecorderRef.current.state === 'inactive') {
            settled = true
            stopAll()
            onStateChange('idle')
            onError('I could not hear a clear sentence. Tap the mic and speak a little closer.')
          }
        }

        setMicActive(true)
        setLiveTranscript('Listening… Hindi / Hinglish / Urdu / English')
        onStateChange('listening')
        recognition.start()

        // Parallel level meter + MediaRecorder backup for Whisper/OpenAI STT
        if (canMedia) {
          try {
            const stream = await navigator.mediaDevices.getUserMedia({
              audio: {
                channelCount: 1,
                echoCancellation: true,
                noiseSuppression: true,
                autoGainControl: true,
              },
            })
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
            const source = context.createMediaStreamSource(stream)
            const analyser = context.createAnalyser()
            analyser.fftSize = 2048
            source.connect(analyser)
            const samples = new Uint8Array(analyser.fftSize)
            let speechStartedAt = 0
            let lastSpeechAt = 0
            const recordingStartedAt = performance.now()

            const transcribeBlob = async (blob: Blob) => {
              if (settled) return
              if (webSpeechFinalRef.current.trim()) return
              if (blob.size < 1200) return
              settled = true
              stopAll()
              setLiveTranscript('Recognising with server Whisper…')
              onStateChange('thinking')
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
                })
                if (!response.ok) throw new Error(`Speech recognition HTTP ${response.status}`)
                const result = await response.json()
                const transcript = String(result.text || '').trim()
                if (!result.ok || !transcript) {
                  throw new Error(result.error || 'No clear speech detected.')
                }
                await finishWithTranscript(transcript, result.engine || 'Whisper')
              } catch (error: any) {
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
            recorder.start(250)

            const monitor = () => {
              if (!mediaRecorderRef.current || mediaRecorderRef.current.state !== 'recording') return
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
              if ((speechStartedAt && now - lastSpeechAt > 1100 && now - speechStartedAt > 400) ||
                  now - recordingStartedAt > 30000) {
                try { recognition.stop() } catch {}
                try { recorder.stop() } catch {}
                return
              }
              micRafRef.current = requestAnimationFrame(monitor)
            }
            micRafRef.current = requestAnimationFrame(monitor)
          } catch {
            // Web Speech alone is enough if MediaRecorder path fails.
          }
        }
        return
      } catch (error: any) {
        recognitionRef.current = null
        // Fall through to MediaRecorder-only path.
      }
    }

    if (!canMedia) {
      onError('Microphone capture is unavailable in this WebView.')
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
        if (blob.size < 1200) {
          setLiveTranscript('')
          onStateChange('idle')
          onError('I could not hear a clear sentence. Please try again, a little closer to the microphone.')
          return
        }
        setLiveTranscript('Recognising Hindi / Hinglish / Urdu / English…')
        onStateChange('thinking')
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
        cleanupMic()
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
        if ((speechStartedAt && now - lastSpeechAt > 1100 && now - speechStartedAt > 400) ||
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
      onStateChange('idle')
      onError(error?.name === 'NotAllowedError'
        ? 'Microphone permission was denied. Allow microphone access for this AYAT site.'
        : (error?.message || 'Could not start the microphone. Check your input device.'))
    }
  }
  toggleMicRef.current = toggleMic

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

        <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
          <button
            onClick={() => {
              const next = !alwaysListening
              alwaysListeningRef.current = next
              setAlwaysListening(next)
              if (next && !micActive) {
                void toggleMicRef.current?.()
              }
              if (!next && micActive) {
                void toggleMicRef.current?.()
              }
            }}
            style={{
              padding: '5px 9px',
              borderRadius: 6,
              background: alwaysListening ? '#103B36' : '#171A1E',
              color: alwaysListening ? '#38B889' : '#C7C0B0',
              border: '1px solid rgba(197,164,109,0.3)',
              cursor: 'pointer',
              fontSize: 11,
              display: 'inline-flex',
              alignItems: 'center',
              gap: 4,
            }}
          >
            {alwaysListening ? <Mic size={13} /> : <MicOff size={13} />}
            {alwaysListening ? 'Always Listening' : 'Start Always Listening'}
          </button>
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
            <Square size={11} /> Interrupt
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
