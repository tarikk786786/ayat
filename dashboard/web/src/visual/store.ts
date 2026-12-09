import { create } from 'zustand'
import { resolveQuality, type QualityProfile, type VisualQualityTier } from './quality'
import type { VisualSessionState } from './tokens'

interface VisualExperienceState {
  sessionState: VisualSessionState
  audioLevel: number
  emotion: string
  reducedMotion: boolean
  preferEco: boolean
  force2D: boolean
  quality: QualityProfile
  setSessionState: (state: VisualSessionState) => void
  setAudioLevel: (level: number) => void
  setEmotion: (emotion: string) => void
  setReducedMotion: (value: boolean) => void
  setPreferEco: (value: boolean) => void
  setForce2D: (value: boolean) => void
  refreshQuality: () => void
}

function buildQuality(s: Pick<VisualExperienceState, 'reducedMotion' | 'preferEco' | 'force2D'>): QualityProfile {
  return resolveQuality({
    reducedMotion: s.reducedMotion,
    preferEco: s.preferEco,
    force2D: s.force2D,
  })
}

export const useVisualExperience = create<VisualExperienceState>((set, get) => ({
  sessionState: 'idle',
  audioLevel: 0,
  emotion: 'calm',
  reducedMotion: false,
  preferEco: false,
  force2D: false,
  quality: resolveQuality({ reducedMotion: false }),
  setSessionState: (sessionState) => set({ sessionState }),
  setAudioLevel: (audioLevel) => set({ audioLevel: Math.max(0, Math.min(1, audioLevel)) }),
  setEmotion: (emotion) => set({ emotion }),
  setReducedMotion: (reducedMotion) => {
    const next = { ...get(), reducedMotion }
    set({ reducedMotion, quality: buildQuality(next) })
  },
  setPreferEco: (preferEco) => {
    const next = { ...get(), preferEco }
    set({ preferEco, quality: buildQuality(next) })
  },
  setForce2D: (force2D) => {
    const next = { ...get(), force2D }
    set({ force2D, quality: buildQuality(next) })
  },
  refreshQuality: () => set({ quality: buildQuality(get()) }),
}))

export type { VisualQualityTier }
