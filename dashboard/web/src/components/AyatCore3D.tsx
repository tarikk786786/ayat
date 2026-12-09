import React, { useMemo, useRef, useState } from 'react'
import { Canvas, useFrame } from '@react-three/fiber'
import { OrbitControls } from '@react-three/drei'
import * as THREE from 'three'
import { ParticleOrb } from '../visual/ParticleOrb'
import { VrmCompanion, useVrmAvailability } from '../visual/VrmCompanion'
import { ModestCompanionPortrait } from '../visual/ModestCompanionPortrait'

export type AyatState =
  | 'idle'
  | 'listening'
  | 'thinking'
  | 'responding'
  | 'speaking'
  | 'interrupted'
  | 'happy'
  | 'calm'
  | 'concerned'
  | 'executing'
  | 'completed'
  | 'error'

export type AyatVisualMode = 'core' | 'avatar'
export type AyatOutfit = 'emerald_gold' | 'cream_pearl' | 'royal_olive'
export type AyatGesture = 'idle' | 'salaam' | 'namaste'

const OUTFIT_COLORS: Record<AyatOutfit, { drape: string; trim: string }> = {
  emerald_gold: { drape: '#103B36', trim: '#C5A46D' },
  cream_pearl: { drape: '#E8DFCA', trim: '#C5A46D' },
  royal_olive: { drape: '#1D332B', trim: '#D8BE8B' },
}

interface CoreProps {
  state: AyatState
  mode?: AyatVisualMode
  outfit?: AyatOutfit
  hijab?: boolean
  gesture?: AyatGesture
  audioLevel?: number
  reducedMotion: boolean
  /** Particle budget from Visual Experience quality tier */
  particleCount?: number
  onCoreClick: () => void
}

const STATE_COLORS: Record<AyatState, string> = {
  idle: '#C5A46D',
  calm: '#C5A46D',
  listening: '#38B889',
  thinking: '#D8BE8B',
  responding: '#63D2A6',
  speaking: '#F7F2E7',
  interrupted: '#E09F3E',
  happy: '#45D09E',
  concerned: '#D9A441',
  executing: '#C5A46D',
  completed: '#38B889',
  error: '#D9534F',
}

function AyatRiggedAvatar({
  state,
  outfit = 'emerald_gold',
  hijab = true,
  gesture = 'idle',
  audioLevel = 0,
  reducedMotion,
  onCoreClick,
}: CoreProps) {
  const headGroup = useRef<THREE.Group>(null)
  const handRef = useRef<THREE.Group>(null)
  const palette = OUTFIT_COLORS[outfit]
  const upperLipRef = useRef<THREE.Mesh>(null)
  const lowerLipRef = useRef<THREE.Mesh>(null)
  const leftLidRef = useRef<THREE.Mesh>(null)
  const rightLidRef = useRef<THREE.Mesh>(null)
  const leftBrowRef = useRef<THREE.Mesh>(null)
  const rightBrowRef = useRef<THREE.Mesh>(null)
  const leftPupilRef = useRef<THREE.Mesh>(null)
  const rightPupilRef = useRef<THREE.Mesh>(null)
  const haloRef = useRef<THREE.Mesh>(null)
  const accent = STATE_COLORS[state]

  useFrame((clockState, delta) => {
    const t = clockState.clock.elapsedTime
    const dt = Math.min(0.05, delta)

    // Target head pose by state
    let targetYaw = Math.sin(t * 0.45) * 0.08
    let targetPitch = Math.sin(t * 0.35) * 0.03
    let targetRoll = 0
    if (state === 'listening') {
      targetPitch = 0.07 + Math.sin(t * 2.2) * 0.025
      targetRoll = 0.04
    } else if (state === 'thinking' || state === 'responding') {
      targetYaw = 0.16 + Math.sin(t * 0.8) * 0.08
      targetPitch = -0.06
      targetRoll = -0.06
    } else if (state === 'executing') {
      // Working / automation focus — slight forward lean, steady gaze
      targetPitch = 0.05
      targetYaw = Math.sin(t * 1.4) * 0.04
      targetRoll = 0
    } else if (state === 'interrupted') {
      targetPitch = -0.08
      targetYaw = -0.1
    } else if (state === 'happy') {
      targetPitch = 0.04 + Math.sin(t * 3.5) * 0.03
    } else if (state === 'concerned') {
      targetPitch = 0.06
      targetRoll = 0.05
    } else if (state === 'completed') {
      targetPitch = 0.05
      targetYaw = 0.04
    }
    if (gesture === 'salaam') {
      targetPitch += 0.12
    } else if (gesture === 'namaste') {
      targetPitch += 0.18
    }
    if (handRef.current && !reducedMotion) {
      handRef.current.position.y = -0.62 + (gesture !== 'idle' ? Math.sin(t * 2.4) * 0.03 : 0)
    }

    if (headGroup.current && !reducedMotion) {
      headGroup.current.rotation.y = THREE.MathUtils.lerp(headGroup.current.rotation.y, targetYaw, dt * 4.5)
      headGroup.current.rotation.x = THREE.MathUtils.lerp(headGroup.current.rotation.x, targetPitch, dt * 4.5)
      headGroup.current.rotation.z = THREE.MathUtils.lerp(headGroup.current.rotation.z, targetRoll, dt * 4.5)
    }

    // Natural blinking + expressive eyelid squint
    const blinkCycle = t % 4.1
    const isBlinking = !reducedMotion && blinkCycle > 3.92
    const lidScaleY = isBlinking ? 1.0 : state === 'happy' ? 0.32 : state === 'concerned' ? 0.22 : 0.08
    if (leftLidRef.current && rightLidRef.current) {
      leftLidRef.current.scale.y = THREE.MathUtils.lerp(leftLidRef.current.scale.y, lidScaleY, dt * 18)
      rightLidRef.current.scale.y = THREE.MathUtils.lerp(rightLidRef.current.scale.y, lidScaleY, dt * 18)
    }

    // Subtle eye gaze tracking
    const gazeX = reducedMotion ? 0 : state === 'thinking' ? 0.022 : Math.sin(t * 0.65) * 0.015
    const gazeY = reducedMotion ? 0 : state === 'thinking' ? 0.015 : Math.cos(t * 0.5) * 0.008
    if (leftPupilRef.current && rightPupilRef.current) {
      leftPupilRef.current.position.x = -0.21 + gazeX
      rightPupilRef.current.position.x = 0.21 + gazeX
      leftPupilRef.current.position.y = 0.12 + gazeY
      rightPupilRef.current.position.y = 0.12 + gazeY
    }

    // Expressive eyebrows
    const browRaise = state === 'happy' ? 0.025 : state === 'listening' ? 0.015 : state === 'concerned' ? -0.015 : 0
    const browTilt = state === 'concerned' ? 0.18 : state === 'thinking' ? -0.12 : 0
    if (leftBrowRef.current && rightBrowRef.current) {
      leftBrowRef.current.position.y = THREE.MathUtils.lerp(leftBrowRef.current.position.y, 0.24 + browRaise, dt * 6)
      rightBrowRef.current.position.y = THREE.MathUtils.lerp(rightBrowRef.current.position.y, 0.24 + browRaise, dt * 6)
      leftBrowRef.current.rotation.z = THREE.MathUtils.lerp(leftBrowRef.current.rotation.z, browTilt, dt * 6)
      rightBrowRef.current.rotation.z = THREE.MathUtils.lerp(rightBrowRef.current.rotation.z, -browTilt, dt * 6)
    }

    // Phoneme/viseme-style audio-reactive mouth articulation
    const speakingEnergy =
      state === 'speaking' && !reducedMotion
        ? Math.max(audioLevel, 0.18 + Math.abs(Math.sin(t * 12.5)) * 0.35 + Math.abs(Math.cos(t * 7.3)) * 0.2)
        : 0
    if (upperLipRef.current && lowerLipRef.current) {
      const jawDrop = speakingEnergy * 0.075
      lowerLipRef.current.position.y = THREE.MathUtils.lerp(lowerLipRef.current.position.y, -0.22 - jawDrop, dt * 20)
      upperLipRef.current.position.y = THREE.MathUtils.lerp(upperLipRef.current.position.y, -0.195 + jawDrop * 0.22, dt * 20)
      const smileWidth = state === 'happy' ? 1.18 : state === 'concerned' ? 0.85 : 1.0
      upperLipRef.current.scale.x = THREE.MathUtils.lerp(upperLipRef.current.scale.x, smileWidth, dt * 8)
      lowerLipRef.current.scale.x = THREE.MathUtils.lerp(lowerLipRef.current.scale.x, smileWidth * 0.92, dt * 8)
    }

    if (haloRef.current && !reducedMotion) {
      haloRef.current.rotation.z += dt * (state === 'speaking' ? 0.8 : 0.25)
    }
  })

  return (
    <group onClick={onCoreClick} position={[0, -0.05, 0]} scale={1.12}>
      {/* Soft ground — kept below face framing */}
      <mesh position={[0, -1.92, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[1.4, 48]} />
        <meshStandardMaterial color="#06100e" roughness={0.95} metalness={0.05} />
      </mesh>

      {/* Subtle state aura behind shoulders — never the hero visual */}
      <mesh ref={haloRef} position={[0, -0.15, -0.85]}>
        <torusGeometry args={[0.92, 0.008, 10, 64]} />
        <meshStandardMaterial color={accent} emissive={accent} emissiveIntensity={0.28} metalness={0.7} roughness={0.3} transparent opacity={0.55} />
      </mesh>

      {/* Upper body / modest abaya torso */}
      <mesh position={[0, -1.05, 0]}>
        <cylinderGeometry args={[0.42, 0.72, 1.35, 36]} />
        <meshStandardMaterial color={palette.drape} roughness={0.7} metalness={0.1} />
      </mesh>
      <mesh position={[0, -0.42, 0.02]} rotation={[Math.PI / 2, 0, 0]}>
        <torusGeometry args={[0.44, 0.022, 12, 48]} />
        <meshStandardMaterial color={palette.trim} metalness={0.85} roughness={0.2} />
      </mesh>

      {/* Arms — idle hang / gesture raise */}
      <group position={[-0.55, -0.55, 0.05]} rotation={[0.15, 0, gesture === 'salaam' ? 0.9 : 0.35]}>
        <mesh position={[0, -0.28, 0]}>
          <capsuleGeometry args={[0.07, 0.42, 6, 12]} />
          <meshStandardMaterial color={palette.drape} roughness={0.65} />
        </mesh>
        <mesh position={[0, -0.58, 0.04]}>
          <sphereGeometry args={[0.07, 12, 12]} />
          <meshStandardMaterial color="#D8B092" roughness={0.5} />
        </mesh>
      </group>
      <group position={[0.55, -0.55, 0.05]} rotation={[0.15, 0, gesture === 'namaste' ? -0.55 : -0.35]}>
        <mesh position={[0, -0.28, 0]}>
          <capsuleGeometry args={[0.07, 0.42, 6, 12]} />
          <meshStandardMaterial color={palette.drape} roughness={0.65} />
        </mesh>
        <mesh position={[0, -0.58, 0.04]}>
          <sphereGeometry args={[0.07, 12, 12]} />
          <meshStandardMaterial color="#D8B092" roughness={0.5} />
        </mesh>
      </group>

      {gesture !== 'idle' && (
        <group ref={handRef} position={[gesture === 'salaam' ? -0.22 : 0, -0.35, 0.48]}>
          <mesh rotation={[0.2, 0, gesture === 'salaam' ? -0.35 : 0]}>
            <capsuleGeometry args={[0.065, 0.14, 8, 16]} />
            <meshStandardMaterial color="#D8B092" roughness={0.5} />
          </mesh>
          {gesture === 'namaste' && (
            <mesh position={[0.09, 0, 0]} rotation={[0.2, 0, 0.2]}>
              <capsuleGeometry args={[0.06, 0.14, 8, 16]} />
              <meshStandardMaterial color="#D8B092" roughness={0.5} />
            </mesh>
          )}
        </group>
      )}

      <group ref={headGroup} position={[0, 0.28, 0]}>
        <mesh position={[0, 0.05, -0.08]} scale={[1.06, 1.2, 1.1]}>
          <sphereGeometry args={[0.78, 36, 36]} />
          <meshStandardMaterial color={hijab ? palette.drape : '#1F1815'} roughness={0.72} />
        </mesh>
        {hijab && (
          <mesh position={[0, 0.03, 0.14]} rotation={[0.1, 0, 0]} scale={[0.96, 1.13, 0.98]}>
            <torusGeometry args={[0.65, 0.016, 10, 48]} />
            <meshStandardMaterial color={palette.trim} metalness={0.85} roughness={0.25} />
          </mesh>
        )}

        <mesh position={[0, 0.02, 0.09]} scale={[0.86, 1.06, 0.91]}>
          <sphereGeometry args={[0.65, 36, 36]} />
          <meshStandardMaterial color="#DDB494" roughness={0.55} metalness={0.04} />
        </mesh>

        <mesh position={[0, -0.03, 0.67]} scale={[0.045, 0.13, 0.06]}>
          <sphereGeometry args={[1, 12, 12]} />
          <meshStandardMaterial color="#CFA180" roughness={0.55} />
        </mesh>

        <mesh ref={leftBrowRef} position={[-0.21, 0.24, 0.62]}>
          <boxGeometry args={[0.16, 0.02, 0.02]} />
          <meshStandardMaterial color="#231D1A" roughness={0.6} />
        </mesh>
        <mesh ref={rightBrowRef} position={[0.21, 0.24, 0.62]}>
          <boxGeometry args={[0.16, 0.02, 0.02]} />
          <meshStandardMaterial color="#231D1A" roughness={0.6} />
        </mesh>

        <mesh position={[-0.21, 0.12, 0.59]} scale={[1.2, 0.85, 0.7]}>
          <sphereGeometry args={[0.065, 16, 16]} />
          <meshStandardMaterial color="#F7F2E7" roughness={0.25} />
        </mesh>
        <mesh position={[0.21, 0.12, 0.59]} scale={[1.2, 0.85, 0.7]}>
          <sphereGeometry args={[0.065, 16, 16]} />
          <meshStandardMaterial color="#F7F2E7" roughness={0.25} />
        </mesh>
        <mesh ref={leftPupilRef} position={[-0.21, 0.12, 0.632]}>
          <sphereGeometry args={[0.034, 14, 14]} />
          <meshStandardMaterial color="#1B1918" emissive={accent} emissiveIntensity={0.22} />
        </mesh>
        <mesh ref={rightPupilRef} position={[0.21, 0.12, 0.632]}>
          <sphereGeometry args={[0.034, 14, 14]} />
          <meshStandardMaterial color="#1B1918" emissive={accent} emissiveIntensity={0.22} />
        </mesh>
        <mesh ref={leftLidRef} position={[-0.21, 0.15, 0.625]} scale={[1, 0.08, 1]}>
          <boxGeometry args={[0.15, 0.11, 0.05]} />
          <meshStandardMaterial color="#CFA180" roughness={0.6} />
        </mesh>
        <mesh ref={rightLidRef} position={[0.21, 0.15, 0.625]} scale={[1, 0.08, 1]}>
          <boxGeometry args={[0.15, 0.11, 0.05]} />
          <meshStandardMaterial color="#CFA180" roughness={0.6} />
        </mesh>

        <mesh ref={upperLipRef} position={[0, -0.195, 0.63]}>
          <boxGeometry args={[0.19, 0.022, 0.04]} />
          <meshStandardMaterial color="#A95C57" roughness={0.42} />
        </mesh>
        <mesh ref={lowerLipRef} position={[0, -0.22, 0.625]}>
          <boxGeometry args={[0.17, 0.024, 0.04]} />
          <meshStandardMaterial color="#9E524D" roughness={0.42} />
        </mesh>
      </group>
    </group>
  )
}

function hasWebGL(): boolean {
  try {
    const c = document.createElement('canvas')
    return !!(window.WebGLRenderingContext && (c.getContext('webgl') || c.getContext('experimental-webgl')))
  } catch {
    return false
  }
}

export const AyatCore3D: React.FC<CoreProps & { force2D?: boolean; vrmUrl?: string }> = ({
  state,
  mode = 'avatar',
  outfit = 'emerald_gold',
  hijab = true,
  gesture = 'idle',
  audioLevel = 0,
  reducedMotion,
  particleCount = 220,
  force2D = false,
  vrmUrl,
  onCoreClick,
}) => {
  const webglOk = useMemo(() => !force2D && hasWebGL(), [force2D])
  const dprMax = reducedMotion ? 1 : particleCount > 300 ? 1.5 : 1.25
  const [vrmReady, setVrmReady] = useState(false)
  const vrmAvailable = useVrmAvailability(vrmUrl)
  // Humanoid is always the default stage; particle core is support-only opt-in.
  const showAvatar = mode !== 'core'

  if (!webglOk) {
    return (
      <button
        type="button"
        onClick={onCoreClick}
        aria-label={`AYAT Companion (${state})`}
        style={{
          width: 220,
          height: 220,
          borderRadius: '50%',
          background: 'radial-gradient(circle, #103B36 0%, #171A1E 75%)',
          border: `2px solid ${STATE_COLORS[state]}`,
          color: '#F7F2E7',
          cursor: 'pointer',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          margin: 'auto',
          transform: state === 'speaking' ? `scale(${1 + audioLevel * 0.08})` : 'scale(1)',
          transition: 'transform 80ms ease-out',
        }}
      >
        <span style={{ fontSize: 22, letterSpacing: 6, fontWeight: 600 }}>AYAT</span>
        <span style={{ fontSize: 11, color: STATE_COLORS[state], marginTop: 8, textTransform: 'uppercase' }}>{state}</span>
      </button>
    )
  }

  // Portrait-first: SVG humanoid is the hero (always readable). WebGL is enhancement / VRM / particle support.
  if (showAvatar) {
    return (
      <div
        style={{ width: '100%', height: '100%', minHeight: 360, position: 'relative' }}
        data-ayat-vxe="companion"
        data-ayat-mode="humanoid"
        onClick={onCoreClick}
        role="img"
        aria-label={`AYAT companion (${state})`}
      >
        <ModestCompanionPortrait state={state} audioLevel={audioLevel} hijab={hijab} gesture={gesture} />
        {vrmAvailable && webglOk && (
          <div style={{ position: 'absolute', inset: 0, opacity: vrmReady ? 1 : 0, pointerEvents: 'none' }}>
            <Canvas camera={{ position: [0, 0.42, 2.45], fov: 34 }} dpr={[1, dprMax]}>
              <color attach="background" args={['#071411']} />
              <ambientLight intensity={0.85} />
              <directionalLight position={[2.2, 3.4, 4]} intensity={1.55} color="#FFF8EC" />
              <VrmCompanion
                url={vrmUrl}
                state={state}
                audioLevel={audioLevel}
                reducedMotion={reducedMotion}
                onLoadState={(s) => setVrmReady(s === 'ready')}
              />
            </Canvas>
          </div>
        )}
      </div>
    )
  }

  // Support-core mode: portrait remains the readable hero; particles are a small corner chrome only.
  return (
    <div
      style={{ width: '100%', height: '100%', minHeight: 360, position: 'relative' }}
      data-ayat-vxe="companion"
      data-ayat-mode="humanoid-support-core"
      onClick={onCoreClick}
      role="img"
      aria-label={`AYAT companion (${state}) with support core`}
    >
      <ModestCompanionPortrait state={state} audioLevel={audioLevel} hijab={hijab} gesture={gesture} />
      {webglOk && (
        <div
          style={{
            position: 'absolute',
            right: 10,
            bottom: 10,
            width: 96,
            height: 96,
            borderRadius: 12,
            overflow: 'hidden',
            border: '1px solid rgba(197,164,109,0.35)',
            background: '#071411',
            pointerEvents: 'none',
          }}
          aria-hidden
        >
          <Canvas camera={{ position: [0, 0.25, 3.4], fov: 40 }} dpr={[1, 1.25]}>
            <color attach="background" args={['#071411']} />
            <ambientLight intensity={0.6} />
            <ParticleOrb
              state={state}
              audioLevel={audioLevel}
              reducedMotion={reducedMotion}
              particleCount={Math.min(particleCount, 80)}
            />
          </Canvas>
        </div>
      )}
    </div>
  )
}
