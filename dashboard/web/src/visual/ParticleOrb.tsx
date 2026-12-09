import React, { useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'
import { STATE_ACCENT, type VisualSessionState } from './tokens'

function fibonacciSphere(count: number, radius: number): Float32Array {
  const positions = new Float32Array(count * 3)
  const golden = Math.PI * (3 - Math.sqrt(5))
  for (let i = 0; i < count; i++) {
    const y = 1 - (i / Math.max(1, count - 1)) * 2
    const r = Math.sqrt(Math.max(0, 1 - y * y))
    const theta = golden * i
    positions[i * 3] = Math.cos(theta) * r * radius
    positions[i * 3 + 1] = y * radius
    positions[i * 3 + 2] = Math.sin(theta) * r * radius
  }
  return positions
}

export interface ParticleOrbProps {
  state: VisualSessionState
  audioLevel?: number
  reducedMotion?: boolean
  particleCount?: number
  onCoreClick?: () => void
}

/**
 * State-driven particle sphere for the AYAT companion core.
 * Custom R3F Points — no tsParticles dependency in V1.
 */
export function ParticleOrb({
  state,
  audioLevel = 0,
  reducedMotion = false,
  particleCount = 220,
  onCoreClick,
}: ParticleOrbProps) {
  const pointsRef = useRef<THREE.Points>(null)
  const coreRef = useRef<THREE.Mesh>(null)
  const ringRef = useRef<THREE.Mesh>(null)
  const accent = STATE_ACCENT[state] || STATE_ACCENT.idle

  const count = Math.max(32, Math.min(480, particleCount))
  const { geometry, base } = useMemo(() => {
    const positions = fibonacciSphere(count, 1.35)
    const geo = new THREE.BufferGeometry()
    geo.setAttribute('position', new THREE.BufferAttribute(positions, 3))
    return { geometry: geo, base: positions.slice(0) }
  }, [count])

  const speed = useMemo(() => {
    if (reducedMotion) return 0.04
    switch (state) {
      case 'thinking':
      case 'responding':
        return 1.4
      case 'speaking':
        return 1.1
      case 'listening':
        return 0.75
      case 'executing':
        return 1.25
      case 'error':
      case 'interrupted':
        return 1.6
      default:
        return 0.32
    }
  }, [state, reducedMotion])

  useFrame((clockState, delta) => {
    const t = clockState.clock.elapsedTime
    const dt = Math.min(0.05, delta)
    // In reduced-motion mode keep a stable still frame: avoid per-frame CPU
    // writes to every particle and unnecessary object transforms.
    if (reducedMotion) return
    const pts = pointsRef.current
    if (pts) {
      pts.rotation.y += dt * speed * 0.35
      pts.rotation.x = Math.sin(t * 0.25) * 0.12
      const attr = pts.geometry.getAttribute('position') as THREE.BufferAttribute
      const breath =
        1 +
        Math.sin(t * (state === 'speaking' ? 5.5 : 1.8)) * (state === 'speaking' ? 0.045 : 0.02) +
        audioLevel * 0.08
      for (let i = 0; i < count; i++) {
        const i3 = i * 3
        attr.array[i3] = base[i3] * breath
        attr.array[i3 + 1] = base[i3 + 1] * breath
        attr.array[i3 + 2] = base[i3 + 2] * breath
      }
      attr.needsUpdate = true
    }
    if (coreRef.current) {
      const s = 1 + (state === 'speaking' ? audioLevel * 0.12 : 0) + (reducedMotion ? 0 : Math.sin(t * 2) * 0.02)
      coreRef.current.scale.setScalar(s)
      coreRef.current.rotation.y += dt * speed * 0.4
    }
    if (ringRef.current) {
      ringRef.current.rotation.z += dt * speed * 0.55
      ringRef.current.rotation.x = Math.PI / 2.5
    }
  })

  return (
    <group onClick={onCoreClick}>
      <mesh ref={coreRef}>
        <icosahedronGeometry args={[0.42, 1]} />
        <meshStandardMaterial
          color={accent}
          emissive={accent}
          emissiveIntensity={state === 'listening' || state === 'speaking' ? 0.55 : 0.32}
          metalness={0.7}
          roughness={0.22}
        />
      </mesh>
      <mesh ref={ringRef}>
        <torusGeometry args={[1.55, 0.018, 12, 96]} />
        <meshStandardMaterial color="#C5A46D" emissive="#C5A46D" emissiveIntensity={0.28} metalness={0.85} roughness={0.2} />
      </mesh>
      <points ref={pointsRef} geometry={geometry}>
        <pointsMaterial
          size={reducedMotion ? 0.035 : 0.045}
          color={accent}
          sizeAttenuation
          transparent
          opacity={0.85}
          depthWrite={false}
        />
      </points>
    </group>
  )
}
