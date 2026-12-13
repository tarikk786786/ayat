/** AYAT Visual Experience tokens — keep in sync with styles/ayat.css and gui/theme.py */

export const AyatColor = {
  charcoal: '#171A1E',
  bg: '#081412',
  emerald: '#103B36',
  emeraldDeep: '#0E221F',
  gold: '#C5A46D',
  goldSoft: 'rgba(197, 164, 109, 0.24)',
  ivory: '#F7F2E7',
  muted: '#9DB5AE',
  jade: '#38B889',
  amber: '#D9A441',
  crimson: '#D9534F',
} as const

export type VisualSessionState =
  | 'idle'
  | 'neutral'
  | 'listening'
  | 'thinking'
  | 'focused'
  | 'responding'
  | 'speaking'
  | 'interrupted'
  | 'happy'
  | 'excited'
  | 'curious'
  | 'empathetic'
  | 'calm'
  | 'concerned'
  | 'executing'
  | 'completed'
  | 'error'

export const STATE_ACCENT: Record<VisualSessionState, string> = {
  idle: AyatColor.gold,
  neutral: AyatColor.gold,
  calm: AyatColor.gold,
  listening: AyatColor.jade,
  thinking: '#D8BE8B',
  focused: '#D8BE8B',
  responding: '#63D2A6',
  speaking: AyatColor.ivory,
  interrupted: '#E09F3E',
  happy: '#45D09E',
  excited: '#45D09E',
  curious: '#63D2A6',
  empathetic: AyatColor.jade,
  concerned: AyatColor.amber,
  executing: AyatColor.gold,
  completed: AyatColor.jade,
  error: AyatColor.crimson,
}

/** Motion durations (ms) — Motion/CSS should use these, not invent per-component times. */
export const MotionToken = {
  micro: 140,
  panel: 260,
  scene: 480,
} as const

export const ParticleBudget = {
  eco: 64,
  balanced: 220,
  high: 480,
} as const
