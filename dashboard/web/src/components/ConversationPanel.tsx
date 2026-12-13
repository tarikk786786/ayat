import React, { useEffect, useRef, useState } from 'react'
import {
  Activity,
  Copy,
  Mic,
  MicOff,
  Paperclip,
  Plus,
  Radio,
  RotateCcw,
  Send,
  Square,
  Trash2,
  Volume2,
  VolumeX,
} from 'lucide-react'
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

type TurnStage =
  | 'idle'
  | 'listening'
  | 'speech_detected'
  | 'recognising'
  | 'understanding'
  | 'thinking'
  | 'speaking'
  | 'interrupted'
  | 'error'

type MicMode = 'off' | 'always' | 'ptt'

interface VoiceDiagState {
  micDevice: string
  outputDevice: string
  permission: 'unknown' | 'granted' | 'denied' | 'unsupported'
  inputLevelPct: number
  vadState: 'IDLE' | 'SILENCE' | 'SPEECH_DETECTED' | 'BARGE_IN'
  asrEngine: string
  asrStatus: string
  recognizedTranscript: string
  asrConfidence: number | null
  asrUncertain: boolean
  llmStatus: string
  ttsEngine: string
  ttsVoice: string
  playbackStatus: 'IDLE' | 'SYNTHESIZING' | 'PLAYING' | 'COMPLETED' | 'INTERRUPTED' | 'ERROR'
  lastLatencyMs: number | null
  lastError: string
}

const DEFAULT_DIAG: VoiceDiagState = {
  micDevice: 'System Default',
  outputDevice: 'System Default',
  permission: 'unknown',
  inputLevelPct: 0,
  vadState: 'IDLE',
  asrEngine: 'faster-whisper / Sarvam',
  asrStatus: 'READY',
  recognizedTranscript: '',
  asrConfidence: null,
  asrUncertain: false,
  llmStatus: 'READY',
  ttsEngine: 'VEXYL / Sarvam / Azure / Windows SAPI',
  ttsVoice: 'Female (Auto)',
  playbackStatus: 'IDLE',
  lastLatencyMs: null,
  lastError: '',
}

const STAGE_LABELS: Record<TurnStage, string> = {
  idle: 'IDLE',
  listening: 'LISTENING',
  speech_detected: 'SPEECH DETECTED',
  recognising: 'RECOGNISING',
  understanding: 'UNDERSTANDING',
  thinking: 'THINKING',
  speaking: 'SPEAKING',
  interrupted: 'INTERRUPTED',
  error: 'ERROR',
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
  const [micMode, setMicMode] = useState<MicMode>('off')
  const [turnStage, setTurnStage] = useState<TurnStage>('idle')
  const [speechLang, setSpeechLang] = useState<'auto' | 'hi-IN' | 'ur-IN' | 'en-IN'>('auto')
  const [liveTranscript, setLiveTranscript] = useState('')
  const [lastMeta, setLastMeta] = useState<any>(null)
  const [searchTerm, setSearchTerm] = useState('')
  const [uploadStatus, setUploadStatus] = useState('')
  const [showDiag, setShowDiag] = useState(true)
  const [diag, setDiag] = useState<VoiceDiagState>(DEFAULT_DIAG)

  const scrollRef = useRef<HTMLDivElement | null>(null)
  const fileInputRef = useRef<HTMLInputElement | null>(null)

  // Persistent session refs so continuous Always Listening keeps one stream + one audio engine
  const micModeRef = useRef<MicMode>('off')
  const autoSpeakRef = useRef<boolean>(true)
  const speechLangRef = useRef<'auto' | 'hi-IN' | 'ur-IN' | 'en-IN'>('auto')
  const micStreamRef = useRef<MediaStream | null>(null)
  const micCtxRef = useRef<AudioContext | null>(null)
  const micAnalyserRef = useRef<AnalyserNode | null>(null)
  const micTimerRef = useRef<number | null>(null)
  const activeRecorderRef = useRef<MediaRecorder | null>(null)
  const segmentChunksRef = useRef<Blob[]>([])
  const segmentDiscardedRef = useRef<boolean>(false)

  // Persistent Web Audio playback refs (unlocked on explicit click, never stale HTML5 autoplay)
  const playbackCtxRef = useRef<AudioContext | null>(null)
  const playbackSourceRef = useRef<AudioBufferSourceNode | null>(null)
  const playbackRafRef = useRef<number | null>(null)
  const playbackAbortRef = useRef<AbortController | null>(null)
  const playbackDoneResolveRef = useRef<(() => void) | null>(null)

  // Turn coordination, cancellation & echo prevention refs
  const isSpeakingRef = useRef<boolean>(false)
  const isProcessingTurnRef = useRef<boolean>(false)
  const cooldownUntilRef = useRef<number>(0)
  const lastSubmittedRef = useRef<{ text: string; ts: number }>({ text: '', ts: 0 })
  const chatAbortRef = useRef<AbortController | null>(null)
  const transcriptionAbortRef = useRef<AbortController | null>(null)
  const turnGenerationRef = useRef<number>(0)
  const activeTurnIdRef = useRef<string | null>(null)

  useEffect(() => {
    autoSpeakRef.current = autoSpeak
  }, [autoSpeak])

  useEffect(() => {
    speechLangRef.current = speechLang
  }, [speechLang])

  const turnStageRef = useRef<TurnStage>('idle')

  const patchDiag = (partial: Partial<VoiceDiagState>) => {
    setDiag((prev) => ({ ...prev, ...partial }))
  }

  const updateStage = (stage: TurnStage, avatarState?: AyatState) => {
    turnStageRef.current = stage
    setTurnStage(stage)
    if (avatarState) {
      onStateChange(avatarState)
      return
    }
    const map: Record<TurnStage, AyatState> = {
      idle: 'idle',
      listening: 'listening',
      speech_detected: 'listening',
      recognising: 'thinking',
      understanding: 'thinking',
      thinking: 'thinking',
      speaking: 'speaking',
      interrupted: 'interrupted',
      error: 'error',
    }
    onStateChange(map[stage])
  }

  const unlockPlaybackAudio = (): AudioContext | null => {
    try {
      const Ctx = window.AudioContext || (window as any).webkitAudioContext
      if (!Ctx) return null
      if (!playbackCtxRef.current || playbackCtxRef.current.state === 'closed') {
        playbackCtxRef.current = new Ctx()
      }
      if (playbackCtxRef.current.state === 'suspended') {
        void playbackCtxRef.current.resume()
      }
      return playbackCtxRef.current
    } catch {
      return null
    }
  }

  const refreshBackendDiagnostics = async () => {
    try {
      const r = await fetch('/api/voice/diagnostics', { headers: authHeaders() })
      if (!r.ok) return
      const d = await r.json()
      const ad = d.audio_devices || {}
      patchDiag({
        micDevice: ad.input_name || 'System Default',
        outputDevice: ad.output_name || 'System Default',
        asrEngine: d.stt_engines?.sarvam_saaras?.installed
          ? 'Sarvam Saaras + faster-whisper'
          : d.stt_engines?.faster_whisper?.installed
          ? `faster-whisper (${d.stt_engines?.whisper_model?.name || 'small'})`
          : 'STT Unavailable',
      })
    } catch {}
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
      void refreshBackendDiagnostics()
    }
    return () => {
      turnGenerationRef.current += 1
      if (activeTurnIdRef.current) {
        void fetch('/api/chat/cancel', {
          method: 'POST',
          headers: authHeaders(),
          body: JSON.stringify({ turn_id: activeTurnIdRef.current }),
          keepalive: true,
        }).catch(() => {})
        activeTurnIdRef.current = null
      }
      chatAbortRef.current?.abort()
      transcriptionAbortRef.current?.abort()
      stopAllVoice()
    }
  }, [hasToken])

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight
    }
  }, [messages, liveTranscript])

  const stopAudioPlayback = (markInterrupted = false) => {
    if (playbackAbortRef.current) {
      playbackAbortRef.current.abort()
      playbackAbortRef.current = null
    }
    if (playbackRafRef.current) {
      cancelAnimationFrame(playbackRafRef.current)
      playbackRafRef.current = null
    }
    if (playbackSourceRef.current) {
      try {
        playbackSourceRef.current.onended = null
        playbackSourceRef.current.stop()
        playbackSourceRef.current.disconnect()
      } catch {}
      playbackSourceRef.current = null
    }
    isSpeakingRef.current = false
    cooldownUntilRef.current = performance.now() + 320
    onAudioLevel(0)
    if (markInterrupted) {
      patchDiag({ playbackStatus: 'INTERRUPTED' })
    }
    if (playbackDoneResolveRef.current) {
      const resolve = playbackDoneResolveRef.current
      playbackDoneResolveRef.current = null
      resolve()
    }
  }

  const cancelPendingBackendAndFetches = () => {
    turnGenerationRef.current += 1
    if (activeTurnIdRef.current) {
      void fetch('/api/chat/cancel', {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify({ turn_id: activeTurnIdRef.current }),
        keepalive: true,
      }).catch(() => {})
      activeTurnIdRef.current = null
    }
    chatAbortRef.current?.abort()
    chatAbortRef.current = null
    transcriptionAbortRef.current?.abort()
    transcriptionAbortRef.current = null
  }

  const interruptAyat = () => {
    const interruptedGen = turnGenerationRef.current + 1
    cancelPendingBackendAndFetches()
    stopAudioPlayback(true)
    setSending(false)
    isProcessingTurnRef.current = false
    if (micModeRef.current === 'always') {
      updateStage('interrupted')
      setLiveTranscript('Interrupted — listening for Tarik...')
      window.setTimeout(() => {
        if (turnGenerationRef.current === interruptedGen && micModeRef.current === 'always' && !isProcessingTurnRef.current) {
          updateStage('listening')
        }
      }, 300)
    } else {
      updateStage('interrupted')
      window.setTimeout(() => {
        if (turnGenerationRef.current === interruptedGen) updateStage('idle')
      }, 700)
    }
  }

  const playSynthesizedAudio = async (text: string, emotion: string, turnGeneration: number = turnGenerationRef.current): Promise<void> => {
    stopAudioPlayback(false)
    if (turnGenerationRef.current !== turnGeneration) return
    const ctx = unlockPlaybackAudio()
    const ctrl = new AbortController()
    playbackAbortRef.current = ctrl
    let hadError = false

    patchDiag({ playbackStatus: 'SYNTHESIZING', lastError: '' })
    updateStage('speaking')

    try {
      const r = await fetch('/api/voice/synthesize', {
        method: 'POST',
        headers: authHeaders(),
        signal: ctrl.signal,
        body: JSON.stringify({
          text,
          preferred_voice: preferredVoice,
          style: voiceStyle,
          emotion,
          speed: voiceSpeed,
        }),
      })
      if (ctrl.signal.aborted || turnGenerationRef.current !== turnGeneration) return
      if (!r.ok) {
        hadError = true
        const msg = `TTS synthesis HTTP ${r.status}`
        patchDiag({ playbackStatus: 'ERROR', lastError: msg })
        onError(msg)
        updateStage(micModeRef.current === 'always' ? 'listening' : 'error')
        return
      }
      const d = await r.json()
      if (!d.ok || !d.audio_b64) {
        hadError = true
        const msg = String(d.error || 'No TTS engine produced audible speech.')
        patchDiag({
          playbackStatus: 'ERROR',
          ttsEngine: d.engine || 'NONE',
          lastError: msg,
        })
        onError(msg)
        updateStage(micModeRef.current === 'always' ? 'listening' : 'error')
        return
      }

      patchDiag({
        ttsEngine: String(d.engine || 'Unknown'),
        ttsVoice: String(d.speaker || 'Female'),
        lastLatencyMs: typeof d.latency_ms === 'number' ? d.latency_ms : null,
      })

      const binStr = atob(d.audio_b64)
      const bytes = new Uint8Array(binStr.length)
      for (let i = 0; i < binStr.length; i++) {
        bytes[i] = binStr.charCodeAt(i)
      }

      if (!ctx) {
        // Fallback element playback with strict format + error propagation
        const mime = d.format === 'mp3' ? 'audio/mpeg' : 'audio/wav'
        const audio = new Audio(`data:${mime};base64,${d.audio_b64}`)
        await new Promise<void>((resolve, reject) => {
          isSpeakingRef.current = true
          patchDiag({ playbackStatus: 'PLAYING' })
          playbackDoneResolveRef.current = resolve
          audio.onended = () => {
            isSpeakingRef.current = false
            cooldownUntilRef.current = performance.now() + 350
            patchDiag({ playbackStatus: 'COMPLETED' })
            onAudioLevel(0)
            resolve()
          }
          audio.onerror = () => reject(new Error('Browser could not decode/play fallback audio'))
          audio.play().catch(reject)
        })
        return
      }

      if (ctx.state === 'suspended') {
        await ctx.resume()
      }
      const audioBuffer = await ctx.decodeAudioData(bytes.buffer.slice(0))
      if (ctrl.signal.aborted) return

      await new Promise<void>((resolve) => {
        const source = ctx.createBufferSource()
        const analyser = ctx.createAnalyser()
        analyser.fftSize = 64
        source.buffer = audioBuffer
        source.connect(analyser)
        analyser.connect(ctx.destination)

        playbackSourceRef.current = source
        playbackDoneResolveRef.current = resolve
        isSpeakingRef.current = true
        patchDiag({ playbackStatus: 'PLAYING' })

        const freqBuf = new Uint8Array(analyser.frequencyBinCount)
        const pump = () => {
          if (!isSpeakingRef.current || playbackSourceRef.current !== source) {
            return
          }
          analyser.getByteFrequencyData(freqBuf)
          let sum = 0
          for (let i = 0; i < freqBuf.length; i++) sum += freqBuf[i]
          const avg = sum / Math.max(1, freqBuf.length)
          onAudioLevel(Math.min(1, avg / 95))
          playbackRafRef.current = requestAnimationFrame(pump)
        }

        source.onended = () => {
          if (playbackRafRef.current) {
            cancelAnimationFrame(playbackRafRef.current)
            playbackRafRef.current = null
          }
          if (playbackSourceRef.current === source) {
            playbackSourceRef.current = null
          }
          isSpeakingRef.current = false
          cooldownUntilRef.current = performance.now() + 360
          onAudioLevel(0)
          patchDiag({ playbackStatus: 'COMPLETED' })
          playbackDoneResolveRef.current = null
          resolve()
        }

        source.start(0)
        playbackRafRef.current = requestAnimationFrame(pump)
      })
    } catch (err: any) {
      if (err?.name === 'AbortError') return
      hadError = true
      isSpeakingRef.current = false
      onAudioLevel(0)
      const msg = err?.message || 'Audio synthesis/playback failed'
      patchDiag({ playbackStatus: 'ERROR', lastError: msg })
      updateStage(micModeRef.current === 'always' ? 'listening' : 'error')
      onError(msg)
    } finally {
      if (playbackAbortRef.current === ctrl) {
        playbackAbortRef.current = null
      }
      if (!isSpeakingRef.current && !hadError) {
        if (micModeRef.current === 'always') {
          updateStage('listening')
        } else {
          updateStage('idle')
        }
      }
    }
  }

  const sendMessage = async (overrideText?: string) => {
    const text = (overrideText ?? input).trim()
    if (!text || sending) return
    const turnGeneration = ++turnGenerationRef.current
    const turnId =
      typeof crypto !== 'undefined' && 'randomUUID' in crypto
        ? crypto.randomUUID().replace(/-/g, '')
        : `ayat_${Date.now()}_${turnGeneration}`
    activeTurnIdRef.current = turnId
    if (!overrideText) setInput('')
    unlockPlaybackAudio()
    setSending(true)
    onError('')
    transcriptionAbortRef.current?.abort()
    transcriptionAbortRef.current = null
    chatAbortRef.current?.abort()
    const chatCtrl = new AbortController()
    chatAbortRef.current = chatCtrl
    stopAudioPlayback(false)
    updateStage('understanding')
    patchDiag({ llmStatus: 'UNDERSTANDING', lastError: '' })

    const optimistic = { id: `tmp_${Date.now()}`, role: 'user', content: text, created_at: Date.now() / 1000 }
    setMessages((prev) => [...prev, optimistic])

    try {
      updateStage('thinking')
      patchDiag({ llmStatus: 'THINKING' })
      const r = await fetch('/api/chat', {
        method: 'POST',
        headers: authHeaders(),
        signal: chatCtrl.signal,
        body: JSON.stringify({ message: text, conversation_id: convId, turn_id: turnId }),
      })
      if (chatCtrl.signal.aborted || turnGenerationRef.current !== turnGeneration) return
      if (!r.ok) throw new Error(`Chat HTTP ${r.status} — sign in or enter PIN to unlock`)
      const d = await r.json()
      if (chatCtrl.signal.aborted || turnGenerationRef.current !== turnGeneration || d.cancelled) return
      setLastMeta(d)
      patchDiag({
        llmStatus: `OK (${d.model_used || 'brain'} · ${d.latency_ms ?? '?'}ms)`,
        lastLatencyMs: typeof d.latency_ms === 'number' ? d.latency_ms : null,
      })
      await loadMessages(convId)
      if (turnGenerationRef.current !== turnGeneration) return
      if (d.reply) {
        setMessages((prev) => {
          const alreadyHas = prev.some((m) => m.role === 'assistant' && String(m.content || '').trim() === String(d.reply).trim())
          return alreadyHas
            ? prev
            : [
                ...prev,
                {
                  id: `asst_${Date.now()}`,
                  role: 'assistant',
                  content: d.reply,
                  language: d.language,
                  emotion: d.emotion?.emotion,
                  latency_ms: d.latency_ms,
                },
              ]
        })
      }
      await loadConversations()
      if (turnGenerationRef.current !== turnGeneration) return

      const emo = d.emotion?.emotion || 'calm'
      if (autoSpeakRef.current && d.reply) {
        await playSynthesizedAudio(d.reply, emo, turnGeneration)
      } else {
        onStateChange(emo === 'happy' ? 'happy' : emo === 'sad' ? 'concerned' : 'idle')
      }
    } catch (e: any) {
      if (e?.name === 'AbortError' || turnGenerationRef.current !== turnGeneration) return
      const msg = e?.message || 'Chat failed'
      patchDiag({ llmStatus: `ERROR: ${msg}`, lastError: msg })
      onError(msg)
      updateStage('error')
    } finally {
      if (chatAbortRef.current === chatCtrl) chatAbortRef.current = null
      if (activeTurnIdRef.current === turnId) activeTurnIdRef.current = null
      if (turnGenerationRef.current === turnGeneration) {
        setSending(false)
        if (micModeRef.current === 'always' && !isSpeakingRef.current) {
          setLiveTranscript('Listening... speak anytime')
          updateStage('listening')
        } else if (micModeRef.current === 'off' && !isSpeakingRef.current && turnStageRef.current !== 'error') {
          updateStage('idle')
        }
      }
    }
  }

  const blobToDataUrl = (blob: Blob): Promise<string> =>
    new Promise((resolve, reject) => {
      const reader = new FileReader()
      reader.onloadend = () => resolve(String(reader.result || ''))
      reader.onerror = () => reject(new Error('Could not read recorded microphone audio'))
      reader.readAsDataURL(blob)
    })

  const processCapturedUtterance = async (blob: Blob) => {
    if (segmentDiscardedRef.current || blob.size < 450) {
      segmentDiscardedRef.current = false
      if (micModeRef.current === 'always' && !isSpeakingRef.current) {
        updateStage('listening')
      }
      return
    }
    if (isProcessingTurnRef.current) return
    const turnGeneration = turnGenerationRef.current
    isProcessingTurnRef.current = true
    transcriptionAbortRef.current?.abort()
    const sttCtrl = new AbortController()
    transcriptionAbortRef.current = sttCtrl
    updateStage('recognising')
    patchDiag({ asrStatus: 'TRANSCRIBING', lastError: '' })
    setLiveTranscript('Recognising speech...')

    try {
      const audioB64 = await blobToDataUrl(blob)
      if (sttCtrl.signal.aborted || turnGenerationRef.current !== turnGeneration) return
      const response = await fetch('/api/voice/transcribe', {
        method: 'POST',
        headers: authHeaders(),
        signal: sttCtrl.signal,
        body: JSON.stringify({ audio_b64: audioB64, language: speechLangRef.current }),
      })
      if (sttCtrl.signal.aborted || turnGenerationRef.current !== turnGeneration) return
      if (!response.ok) throw new Error(`Speech recognition HTTP ${response.status}`)
      const result = await response.json()
      if (sttCtrl.signal.aborted || turnGenerationRef.current !== turnGeneration) return
      const transcript = String(result.text || '').trim()

      if (!result.ok || !transcript) {
        if (result.status === 'NO_SPEECH' || result.status === 'EMPTY_AUDIO') {
          patchDiag({ asrStatus: 'NO_SPEECH (silence filtered)' })
          setLiveTranscript(micModeRef.current === 'always' ? 'No clear speech heard — still listening...' : '')
          return
        }
        throw new Error(result.error || 'Speech recognition returned an error.')
      }

      // Duplicate rapid transcript guard
      const now = Date.now()
      if (
        transcript.toLowerCase() === lastSubmittedRef.current.text.toLowerCase() &&
        now - lastSubmittedRef.current.ts < 2500
      ) {
        patchDiag({ asrStatus: 'DEDUPLICATED' })
        return
      }
      lastSubmittedRef.current = { text: transcript, ts: now }

      patchDiag({
        asrEngine: String(result.engine || 'STT'),
        asrStatus: result.uncertain ? 'UNCERTAIN_LOW_CONFIDENCE' : 'RECOGNIZED',
        recognizedTranscript: transcript,
        asrConfidence: typeof result.confidence === 'number' ? result.confidence : null,
        asrUncertain: Boolean(result.uncertain),
        lastLatencyMs: typeof result.latency_ms === 'number' ? result.latency_ms : null,
      })
      setLiveTranscript(result.uncertain ? `Heard (low confidence): "${transcript}"` : '')
      await sendMessage(transcript)
    } catch (error: any) {
      if (error?.name === 'AbortError' || turnGenerationRef.current !== turnGeneration) return
      const msg = error?.message || 'Speech recognition failed.'
      patchDiag({ asrStatus: 'ERROR', lastError: msg })
      setLiveTranscript('')
      onError(msg)
    } finally {
      if (transcriptionAbortRef.current === sttCtrl) transcriptionAbortRef.current = null
      isProcessingTurnRef.current = false
      if (micModeRef.current === 'always' && !isSpeakingRef.current && turnGenerationRef.current === turnGeneration) {
        setLiveTranscript('Listening... speak anytime')
        updateStage('listening')
      } else if (micModeRef.current === 'off' && turnGenerationRef.current === turnGeneration) {
        setLiveTranscript('')
        updateStage('idle')
      }
    }
  }

  const releaseMicrophoneResources = () => {
    if (micTimerRef.current) {
      window.clearInterval(micTimerRef.current)
      micTimerRef.current = null
    }
    const rec = activeRecorderRef.current
    if (rec && rec.state !== 'inactive') {
      segmentDiscardedRef.current = true
      try {
        rec.stop()
      } catch {}
    }
    activeRecorderRef.current = null
    segmentChunksRef.current = []
    if (micStreamRef.current) {
      micStreamRef.current.getTracks().forEach((t) => t.stop())
      micStreamRef.current = null
    }
    if (micCtxRef.current) {
      micCtxRef.current.close().catch(() => {})
      micCtxRef.current = null
    }
    micAnalyserRef.current = null
    onAudioLevel(0)
  }

  const stopAllVoice = () => {
    micModeRef.current = 'off'
    setMicMode('off')
    cancelPendingBackendAndFetches()
    releaseMicrophoneResources()
    stopAudioPlayback(false)
    setLiveTranscript('')
    patchDiag({ inputLevelPct: 0, vadState: 'IDLE' })
    updateStage('idle')
  }

  const acquirePersistentStream = async (): Promise<MediaStream | null> => {
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') {
      const msg = 'Microphone requires MediaRecorder + getUserMedia in this browser.'
      patchDiag({ permission: 'unsupported', lastError: msg })
      onError(msg)
      return null
    }
    if (micStreamRef.current && micStreamRef.current.active) {
      return micStreamRef.current
    }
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
    const track = stream.getAudioTracks()[0]
    if (track) {
      patchDiag({
        micDevice: track.label || diag.micDevice,
        permission: 'granted',
        lastError: '',
      })
      track.onended = () => {
        if (micModeRef.current !== 'off') {
          const msg = 'Microphone disconnected unexpectedly.'
          micModeRef.current = 'off'
          setMicMode('off')
          releaseMicrophoneResources()
          patchDiag({ vadState: 'IDLE', lastError: msg })
          updateStage('error')
          onError(msg)
        }
      }
    }

    const Ctx = window.AudioContext || (window as any).webkitAudioContext
    const ctx = new Ctx()
    if (ctx.state === 'suspended') await ctx.resume()
    micCtxRef.current = ctx
    const src = ctx.createMediaStreamSource(stream)
    const analyser = ctx.createAnalyser()
    analyser.fftSize = 1024
    src.connect(analyser)
    micAnalyserRef.current = analyser
    return stream
  }

  const startUtteranceSegment = (stream: MediaStream) => {
    if (activeRecorderRef.current && activeRecorderRef.current.state !== 'inactive') return
    const mimeType =
      (typeof MediaRecorder.isTypeSupported === 'function'
        ? ['audio/webm;codecs=opus', 'audio/webm', 'audio/ogg;codecs=opus'].find((t) =>
            MediaRecorder.isTypeSupported(t)
          )
        : '') || ''
    const rec = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream)
    segmentChunksRef.current = []
    segmentDiscardedRef.current = false
    rec.ondataavailable = (ev) => {
      if (ev.data && ev.data.size > 0) segmentChunksRef.current.push(ev.data)
    }
    rec.onstop = () => {
      const chunks = segmentChunksRef.current
      segmentChunksRef.current = []
      if (activeRecorderRef.current === rec) {
        activeRecorderRef.current = null
      }
      const blob = new Blob(chunks, { type: rec.mimeType || 'audio/webm' })
      void processCapturedUtterance(blob)
    }
    rec.onerror = () => {
      segmentChunksRef.current = []
      activeRecorderRef.current = null
      const msg = 'Microphone segment recording failed.'
      patchDiag({ lastError: msg })
      onError(msg)
    }
    activeRecorderRef.current = rec
    rec.start(200)
  }

  const startAlwaysListening = async () => {
    if (micModeRef.current === 'always') {
      stopAllVoice()
      return
    }
    unlockPlaybackAudio()
    stopAudioPlayback(false)
    onError('')

    try {
      const stream = await acquirePersistentStream()
      if (!stream) return

      micModeRef.current = 'always'
      setMicMode('always')
      updateStage('listening')
      setLiveTranscript('Always Listening active — speak naturally in Hinglish or Urdu')
      patchDiag({ vadState: 'SILENCE', lastError: '' })

      const analyser = micAnalyserRef.current!
      const samples = new Uint8Array(analyser.fftSize)

      let speechOnsetFrames = 0
      let bargeInFrames = 0
      let speechStartedAt = 0
      let lastVoiceAt = 0

      if (micTimerRef.current) window.clearInterval(micTimerRef.current)
      micTimerRef.current = window.setInterval(() => {
        if (micModeRef.current !== 'always' || !micAnalyserRef.current || !micStreamRef.current?.active) {
          return
        }
        analyser.getByteTimeDomainData(samples)
        let sum = 0
        for (let i = 0; i < samples.length; i++) {
          const v = (samples[i] - 128) / 128
          sum += v * v
        }
        const rms = Math.sqrt(sum / samples.length)
        const levelPct = Math.min(100, Math.round(rms * 420))
        patchDiag({ inputLevelPct: levelPct })

        const now = performance.now()
        // Echo guard cooldown right after playback stops
        if (!isSpeakingRef.current && now < cooldownUntilRef.current) {
          return
        }

        // Barge-in handling when AYAT is currently speaking aloud
        if (isSpeakingRef.current) {
          if (rms >= 0.055) {
            bargeInFrames += 1
            if (bargeInFrames >= 5) {
              bargeInFrames = 0
              stopAudioPlayback(true)
              patchDiag({ vadState: 'BARGE_IN' })
              updateStage('speech_detected')
              setLiveTranscript('Barge-in detected — listening to Tarik...')
              speechStartedAt = now
              lastVoiceAt = now
              startUtteranceSegment(stream)
            }
          } else {
            bargeInFrames = 0
          }
          return
        }

        onAudioLevel(Math.min(1, rms * 10))
        if (isProcessingTurnRef.current) return

        const speakingNow = rms >= 0.013
        if (speakingNow) {
          speechOnsetFrames += 1
          lastVoiceAt = now
          if (!activeRecorderRef.current && speechOnsetFrames >= 2) {
            speechStartedAt = now
            patchDiag({ vadState: 'SPEECH_DETECTED' })
            updateStage('speech_detected')
            setLiveTranscript('Speech detected...')
            startUtteranceSegment(stream)
          }
        } else {
          speechOnsetFrames = 0
          if (!activeRecorderRef.current) {
            patchDiag({ vadState: 'SILENCE' })
          }
        }

        const rec = activeRecorderRef.current
        if (rec && rec.state === 'recording') {
          const spokeMs = now - speechStartedAt
          const silenceMs = now - lastVoiceAt
          if ((silenceMs >= 1050 && spokeMs >= 320) || spokeMs >= 25000) {
            patchDiag({ vadState: 'SILENCE' })
            rec.stop()
          }
        }
      }, 45)
    } catch (error: any) {
      const msg =
        error?.name === 'NotAllowedError'
          ? 'Microphone permission denied. Allow microphone access in browser/Windows settings.'
          : error?.message || 'Could not open persistent Always Listening microphone stream.'
      patchDiag({ permission: error?.name === 'NotAllowedError' ? 'denied' : 'unknown', lastError: msg })
      updateStage('error')
      onError(msg)
      micModeRef.current = 'off'
      setMicMode('off')
    }
  }

  const startPtt = async () => {
    if (micModeRef.current === 'always') return
    unlockPlaybackAudio()
    stopAudioPlayback(false)
    onError('')
    try {
      const stream = await acquirePersistentStream()
      if (!stream) return
      micModeRef.current = 'ptt'
      setMicMode('ptt')
      patchDiag({ vadState: 'SPEECH_DETECTED' })
      updateStage('speech_detected')
      setLiveTranscript('Push to Talk active — release when finished')
      startUtteranceSegment(stream)
    } catch (error: any) {
      const msg = error?.message || 'Push to Talk failed to access microphone'
      patchDiag({ lastError: msg })
      onError(msg)
      updateStage('error')
    }
  }

  const endPtt = () => {
    if (micModeRef.current !== 'ptt') return
    micModeRef.current = 'off'
    setMicMode('off')
    const rec = activeRecorderRef.current
    if (rec && rec.state === 'recording') {
      rec.stop()
    }
    window.setTimeout(() => {
      if (micModeRef.current === 'off') {
        releaseMicrophoneResources()
      }
    }, 250)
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
      setInput((prev) =>
        prev
          ? `${prev} [Attached: ${d.filename || file.name}]`
          : `Analyze attached file: ${d.filename || file.name}`
      )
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
        void sendMessage(messages[i].content)
        return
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
        void loadMessages('default')
      }
      void loadConversations()
    } catch {}
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', gap: 8 }}>
      {/* Top Controls & Always Listening Mode */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 6, flexWrap: 'wrap' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
          <select
            aria-label="Microphone Language"
            value={speechLang}
            onChange={(e) => setSpeechLang(e.target.value as any)}
            style={{ padding: '5px 8px', borderRadius: 6, background: '#171A1E', color: '#38B889', border: '1px solid rgba(56,184,137,0.35)', fontSize: 11 }}
          >
            <option value="auto">Mic: Auto (Hinglish / Urdu)</option>
            <option value="hi-IN">Mic: Hinglish (hi-IN)</option>
            <option value="ur-IN">Mic: Urdu (ur-IN)</option>
          </select>
          <select
            aria-label="Conversation Session"
            value={convId}
            onChange={(e) => {
              setConvId(e.target.value)
              void loadMessages(e.target.value)
            }}
            style={{ padding: '5px 8px', borderRadius: 6, background: '#171A1E', color: '#F7F2E7', border: '1px solid rgba(197,164,109,0.3)', fontSize: 12 }}
          >
            <option value="default">Default Session</option>
            {conversations
              .filter((c) => c.id !== 'default')
              .map((c) => (
                <option key={c.id} value={c.id}>
                  {c.title}
                </option>
              ))}
          </select>
          <button
            onClick={startNewConversation}
            title="New Conversation"
            style={{ padding: '5px 8px', borderRadius: 6, background: '#171A1E', color: '#C5A46D', border: '1px solid rgba(197,164,109,0.3)', cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4, fontSize: 11 }}
          >
            <Plus size={13} /> New
          </button>
          {convId !== 'default' && (
            <button
              onClick={() => removeConversation(convId)}
              title="Delete Conversation"
              style={{ padding: '5px 8px', borderRadius: 6, background: '#171A1E', color: '#D9534F', border: '1px solid rgba(217,83,79,0.35)', cursor: 'pointer' }}
            >
              <Trash2 size={13} />
            </button>
          )}
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
          <button
            onClick={startAlwaysListening}
            aria-label={micMode === 'always' ? 'Stop Always Listening' : 'Start Always Listening'}
            data-testid="always-listening-btn"
            style={{
              padding: '5px 10px',
              borderRadius: 6,
              background: micMode === 'always' ? '#38B889' : '#103B36',
              color: micMode === 'always' ? '#171A1E' : '#38B889',
              border: '1px solid rgba(56,184,137,0.6)',
              cursor: 'pointer',
              fontSize: 11,
              fontWeight: 700,
              display: 'inline-flex',
              alignItems: 'center',
              gap: 5,
            }}
          >
            <Radio size={13} />
            {micMode === 'always' ? 'Stop Always Listening' : 'Start Always Listening'}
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
          <button
            onClick={() => setShowDiag((v) => !v)}
            title="Toggle Voice Diagnostics"
            style={{ padding: '5px 8px', borderRadius: 6, background: '#171A1E', color: '#C5A46D', border: '1px solid rgba(197,164,109,0.3)', cursor: 'pointer', fontSize: 11, display: 'inline-flex', alignItems: 'center', gap: 4 }}
          >
            <Activity size={12} /> Diag
          </button>
        </div>
      </div>

      {/* Live Turn-Taking & Audio Diagnostics Strip */}
      {showDiag && (
        <div
          data-testid="voice-diagnostics-strip"
          style={{
            padding: '7px 10px',
            borderRadius: 8,
            background: '#101417',
            border: '1px solid rgba(197,164,109,0.24)',
            fontSize: 10,
            display: 'grid',
            gap: 4,
            color: '#CBD5E1',
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8 }}>
            <span>
              Stage:{' '}
              <b data-testid="voice-turn-stage" style={{ color: turnStage === 'error' ? '#D9534F' : '#38B889' }}>
                {STAGE_LABELS[turnStage]}
              </b>{' '}
              · Mode: <b style={{ color: '#C5A46D' }}>{micMode.toUpperCase()}</b> · VAD:{' '}
              <b style={{ color: diag.vadState === 'SPEECH_DETECTED' || diag.vadState === 'BARGE_IN' ? '#38B889' : '#94A3B8' }}>
                {diag.vadState}
              </b>{' '}
              · Level: <b>{diag.inputLevelPct}%</b>
            </span>
            <span>
              Mic: <b>{diag.micDevice}</b> ({diag.permission}) · Out: <b>{diag.outputDevice}</b>
            </span>
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8 }}>
            <span>
              ASR: <b style={{ color: '#C5A46D' }}>{diag.asrEngine}</b> [{diag.asrStatus}]
              {diag.asrConfidence !== null ? ` conf=${diag.asrConfidence}` : ''}
              {diag.asrUncertain ? ' (LOW CONFIDENCE)' : ''} · LLM: <b>{diag.llmStatus}</b>
            </span>
            <span>
              TTS: <b style={{ color: '#38B889' }}>{diag.ttsEngine}</b> ({diag.ttsVoice}) · Playback:{' '}
              <b style={{ color: diag.playbackStatus === 'ERROR' ? '#D9534F' : '#38B889' }}>
                {diag.playbackStatus}
              </b>
              {diag.lastLatencyMs !== null ? ` · ${diag.lastLatencyMs}ms` : ''}
            </span>
          </div>
          {diag.lastError && (
            <div data-testid="voice-diag-error" style={{ color: '#F87171', fontWeight: 600 }}>
              Voice Error: {diag.lastError}
            </div>
          )}
        </div>
      )}

      {/* Quick Commands */}
      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
        {[
          'Assalamu Alaikum AYAT!',
          'Aaj ki Hijri tareekh aur Qibla kya hai?',
          'Mere baare mein tumhe kya yaad hai?',
        ].map((q) => (
          <button
            key={q}
            onClick={() => void sendMessage(q)}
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
      <div
        ref={scrollRef}
        style={{
          flex: 1,
          minHeight: 200,
          maxHeight: 330,
          overflowY: 'auto',
          display: 'flex',
          flexDirection: 'column',
          gap: 10,
          padding: 12,
          background: 'rgba(10, 22, 20, 0.72)',
          borderRadius: 10,
          border: '1px solid rgba(197,164,109,0.22)',
        }}
      >
        {messages.length === 0 && (
          <div className="ayat-welcome-card">
            <div style={{ fontFamily: 'var(--ayat-font-display)', fontSize: 20, color: '#C5A46D', fontWeight: 700, marginBottom: 4 }}>
              Assalamu Alaikum, Tarik!
            </div>
            <div style={{ color: '#9DB5AE', fontSize: 12, lineHeight: 1.5 }}>
              Press <b>Start Always Listening</b> for continuous multi-turn voice conversation, hold <b>PTT</b> for push-to-talk, or type below.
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
                  <button
                    onClick={() => {
                      unlockPlaybackAudio()
                      void playSynthesizedAudio(String(m.content || ''), m.emotion || 'calm')
                    }}
                    title="Speak aloud"
                  >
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
            {liveTranscript}
          </div>
        )}
      </div>

      {lastMeta && (
        <div style={{ fontSize: 10, color: '#8E9994', display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 6 }}>
          <span>
            Model: <b style={{ color: '#C5A46D' }}>{lastMeta.model_used}</b> ({lastMeta.provider_mode})
          </span>
          <span>
            Voice Route: <b style={{ color: '#38B889' }}>{lastMeta.voice?.voice_id}</b> · {lastMeta.voice?.status}
          </span>
        </div>
      )}

      {uploadStatus && <div style={{ fontSize: 11, color: '#38B889' }}>{uploadStatus}</div>}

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
          onClick={startAlwaysListening}
          aria-label={micMode === 'always' ? 'Stop Microphone' : 'Start Always Listening Microphone'}
          title={micMode === 'always' ? 'Stop Always Listening' : 'Start Always Listening'}
          style={{
            padding: '8px 12px',
            borderRadius: 8,
            border: '1px solid rgba(56,184,137,0.5)',
            background: micMode === 'always' ? '#38B889' : '#171A1E',
            color: micMode === 'always' ? '#171A1E' : '#38B889',
            cursor: 'pointer',
            display: 'inline-flex',
            alignItems: 'center',
            gap: 5,
            fontWeight: 700,
          }}
        >
          {micMode === 'always' ? <Mic size={15} /> : <MicOff size={15} />}
        </button>
        <button
          onMouseDown={() => void startPtt()}
          onMouseUp={endPtt}
          onMouseLeave={() => {
            if (micModeRef.current === 'ptt') endPtt()
          }}
          onTouchStart={() => void startPtt()}
          onTouchEnd={endPtt}
          aria-label="Push to Talk"
          title="Hold for Push-to-Talk (Release to send)"
          style={{
            padding: '8px 10px',
            borderRadius: 8,
            border: '1px solid rgba(197,164,109,0.35)',
            background: micMode === 'ptt' ? '#C5A46D' : '#171A1E',
            color: micMode === 'ptt' ? '#171A1E' : '#C5A46D',
            cursor: 'pointer',
            fontSize: 11,
            fontWeight: 700,
            whiteSpace: 'nowrap',
          }}
        >
          {micMode === 'ptt' ? 'REC...' : 'PTT'}
        </button>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && void sendMessage()}
          aria-label="Message AYAT"
          placeholder="Message AYAT in Hinglish or Urdu (spoken) or text..."
          style={{ flex: 1, padding: '8px 12px', borderRadius: 8, border: '1px solid rgba(197,164,109,0.3)', background: '#171A1E', color: '#F7F2E7', fontSize: 13 }}
        />
        <button
          onClick={() => void sendMessage()}
          disabled={sending}
          style={{ padding: '8px 14px', borderRadius: 8, border: 'none', background: '#C5A46D', color: '#171A1E', fontWeight: 700, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 5 }}
        >
          <Send size={14} /> {sending ? '...' : 'Send'}
        </button>
      </div>
    </div>
  )
}
