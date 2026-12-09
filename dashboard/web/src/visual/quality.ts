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

  // Resolve safely in SSR, tests and embedded webviews where browser globals may be absent.
  const nav = typeof navigator !== 'undefined' ? navigator : undefined
  const view = typeof window !== 'undefined' ? window : undefined
  const mem = opts.deviceMemoryGb ?? (nav as (Navigator & { deviceMemory?: number }) | undefined)?.deviceMemory ?? 4
  const cores = opts.cores ?? nav?.hardwareConcurrency ?? 4
  const coarse = view?.matchMedia?.('(pointer: coarse)').matches ?? false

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
