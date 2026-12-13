import { ParticleBudget } from './tokens'

export type VisualQualityTier = 'eco' | 'balanced' | 'high'

export interface QualityProfile {
  tier: VisualQualityTier
  particleCount: number
  allowBloom: boolean
  allowOrbitControls: boolean
  maxDpr: number
  reason: string
}

/** Lightweight heuristic until `detect-gpu` is adopted in V2. */
export function resolveQuality(opts: {
  reducedMotion: boolean
  force2D?: boolean
  preferEco?: boolean
  deviceMemoryGb?: number
  cores?: number
}): QualityProfile {
  if (opts.reducedMotion || opts.force2D || opts.preferEco) {
    return {
      tier: 'eco',
      particleCount: ParticleBudget.eco,
      allowBloom: false,
      allowOrbitControls: false,
      maxDpr: 1,
      reason: opts.reducedMotion ? 'reduced-motion' : opts.force2D ? 'no-webgl' : 'user-eco',
    }
  }

  const mem = opts.deviceMemoryGb ?? (navigator as any).deviceMemory ?? 4
  const cores = opts.cores ?? navigator.hardwareConcurrency ?? 4
  const coarse = window.matchMedia?.('(pointer: coarse)').matches

  if (mem <= 4 || cores <= 4 || coarse) {
    return {
      tier: 'balanced',
      particleCount: ParticleBudget.balanced,
      allowBloom: false,
      allowOrbitControls: true,
      maxDpr: 1.25,
      reason: 'mid-device',
    }
  }

  return {
    tier: 'high',
    particleCount: ParticleBudget.high,
    allowBloom: true,
    allowOrbitControls: true,
    maxDpr: 1.5,
    reason: 'capable-device',
  }
}
