import React, { useMemo, useRef, useState } from 'react'
import { Canvas, useFrame } from '@react-three/fiber'
import { OrbitControls, Sparkles } from '@react-three/drei'
import * as THREE from 'three'
import { ParticleOrb } from '../visual/ParticleOrb'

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

function LivingCoreMesh({ state, audioLevel = 0, reducedMotion, onCoreClick }: CoreProps) {
  const outerRing = useRef<THREE.Mesh>(null)
  const innerRing = useRef<THREE.Mesh>(null)
  const coreOct = useRef<THREE.Mesh>(null)
  const [hovered, setHovered] = useState(false)

  const speed = useMemo(() => {
    if (reducedMotion) return 0.05
    switch (state) {
      case 'thinking':
      case 'responding':
        return 1.55
      case 'speaking':
        return 1.15
      case 'executing':
        return 1.35
      case 'listening':
        return 0.8
      case 'interrupted':
        return 1.8
      default:
        return 0.35
    }
  }, [state, reducedMotion])

  const accent = STATE_COLORS[state]

  useFrame((clockState, delta) => {
    const dt = Math.min(0.05, delta)
    if (outerRing.current) {
      outerRing.current.rotation.z += dt * speed * 0.65
      outerRing.current.rotation.x = Math.PI / 2.6 + Math.sin(clockState.clock.elapsedTime * 0.4) * 0.1
    }
    if (innerRing.current) {
      innerRing.current.rotation.y -= dt * speed * 0.9
    }
    if (coreOct.current) {
      coreOct.current.rotation.y += dt * speed * 0.5
      const baseScale = hovered ? 1.08 : 1.0
      const audioBoost = state === 'speaking' ? audioLevel * 0.16 : 0
      const breath = reducedMotion
        ? 0
        : Math.sin(clockState.clock.elapsedTime * (state === 'speaking' ? 6 : 2)) * (state === 'speaking' ? 0.05 : 0.025)
      const s = baseScale + breath + audioBoost
      coreOct.current.scale.set(s, s, s)
    }
  })

  return (
    <group>
      <mesh ref={coreOct} onClick={onCoreClick} onPointerOver={() => setHovered(true)} onPointerOut={() => setHovered(false)}>
        <octahedronGeometry args={[0.85, 0]} />
        <meshStandardMaterial color={accent} emissive={accent} emissiveIntensity={hovered ? 0.55 : 0.3} metalness={0.65} roughness={0.25} />
      </mesh>
      <mesh ref={outerRing}>
        <torusGeometry args={[1.55, 0.025, 16, 96]} />
        <meshStandardMaterial color="#C5A46D" emissive="#C5A46D" emissiveIntensity={0.25} metalness={0.8} roughness={0.2} />
      </mesh>
      <mesh ref={innerRing} rotation={[Math.PI / 3, 0, 0]}>
        <torusGeometry args={[1.22, 0.018, 16, 80]} />
        <meshStandardMaterial color="#103B36" emissive={accent} emissiveIntensity={0.35} />
      </mesh>
      {!reducedMotion && <Sparkles count={36} scale={4.2} size={1.7} speed={speed * 0.5} color={accent} opacity={0.5} />}
    </group>
  )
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
    } else if (state === 'interrupted') {
      targetPitch = -0.08
      targetYaw = -0.1
    } else if (state === 'happy') {
      targetPitch = 0.04 + Math.sin(t * 3.5) * 0.03
    } else if (state === 'concerned') {
      targetPitch = 0.06
      targetRoll = 0.05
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
    <group onClick={onCoreClick}>
      {/* Subtle state aura ring behind head */}
      <mesh ref={haloRef} position={[0, 0.08, -0.55]}>
        <torusGeometry args={[1.18, 0.015, 12, 72]} />
        <meshStandardMaterial color={accent} emissive={accent} emissiveIntensity={0.45} metalness={0.75} roughness={0.25} />
      </mesh>

      {/* Modest Emerald & Gold Hijab Drape / Shoulders */}
      <mesh position={[0, -1.25, -0.05]}>
        <cylinderGeometry args={[0.62, 1.12, 1.05, 36]} />
        <meshStandardMaterial color={palette.drape} roughness={0.68} metalness={0.12} />
      </mesh>
      <mesh position={[0, -0.78, 0.04]} rotation={[Math.PI / 2, 0, 0]}>
        <torusGeometry args={[0.56, 0.025, 12, 48]} />
        <meshStandardMaterial color={palette.trim} metalness={0.85} roughness={0.2} />
      </mesh>

      {gesture !== 'idle' && (
        <group ref={handRef} position={[gesture === 'salaam' ? -0.18 : 0, -0.62, 0.42]}>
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

      <group ref={headGroup} position={[0, 0.08, 0]}>
        {/* Configurable Hijab Outer Frame vs Natural Hair Crown */}
        <mesh position={[0, 0.05, -0.08]} scale={[1.06, 1.2, 1.1]}>
          <sphereGeometry args={[0.78, 36, 36]} />
          <meshStandardMaterial color={hijab ? palette.drape : '#1F1815'} roughness={0.72} />
        </mesh>
        {/* Gold Hijab Trim */}
        {hijab && (
          <mesh position={[0, 0.03, 0.14]} rotation={[0.1, 0, 0]} scale={[0.96, 1.13, 0.98]}>
            <torusGeometry args={[0.65, 0.016, 10, 48]} />
            <meshStandardMaterial color={palette.trim} metalness={0.85} roughness={0.25} />
          </mesh>
        )}

        {/* Sculpted Face */}
        <mesh position={[0, 0.02, 0.09]} scale={[0.86, 1.06, 0.91]}>
          <sphereGeometry args={[0.65, 36, 36]} />
          <meshStandardMaterial color="#DDB494" roughness={0.55} metalness={0.04} />
        </mesh>

        {/* Subtle Nose Bridge */}
        <mesh position={[0, -0.03, 0.67]} scale={[0.045, 0.13, 0.06]}>
          <sphereGeometry args={[1, 12, 12]} />
          <meshStandardMaterial color="#CFA180" roughness={0.55} />
        </mesh>

        {/* Eyebrows */}
        <mesh ref={leftBrowRef} position={[-0.21, 0.24, 0.62]}>
          <boxGeometry args={[0.16, 0.02, 0.02]} />
          <meshStandardMaterial color="#231D1A" roughness={0.6} />
        </mesh>
        <mesh ref={rightBrowRef} position={[0.21, 0.24, 0.62]}>
          <boxGeometry args={[0.16, 0.02, 0.02]} />
          <meshStandardMaterial color="#231D1A" roughness={0.6} />
        </mesh>

        {/* Eyes: Sclera + Iris/Pupil + Eyelid */}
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

        {/* Articulated Lips */}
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

export const AyatCore3D: React.FC<CoreProps & { force2D?: boolean }> = ({
  state,
  mode = 'avatar',
  outfit = 'emerald_gold',
  hijab = true,
  gesture = 'idle',
  audioLevel = 0,
  reducedMotion,
  particleCount = 220,
  force2D = false,
  onCoreClick,
}) => {
  const webglOk = useMemo(() => !force2D && hasWebGL(), [force2D])
  const dprMax = reducedMotion ? 1 : particleCount > 300 ? 1.5 : 1.25

  if (!webglOk) {
    return (
      <button
        type="button"
        onClick={onCoreClick}
        aria-label={`AYAT Core (${state})`}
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

  return (
    <div style={{ width: '100%', height: '100%', minHeight: 300 }} data-ayat-vxe="companion">
      <Canvas camera={{ position: [0, 0.25, 3.85], fov: 42 }} dpr={[1, dprMax]}>
        <color attach="background" args={['#081412']} />
        <ambientLight intensity={0.6} />
        <pointLight position={[3, 4, 4]} intensity={1.3} color="#F7F2E7" />
        <pointLight position={[-3, -2, 2]} intensity={0.7} color="#103B36" />
        {mode === 'avatar' ? (
          <AyatRiggedAvatar
            state={state}
            outfit={outfit}
            hijab={hijab}
            gesture={gesture}
            audioLevel={audioLevel}
            reducedMotion={reducedMotion}
            onCoreClick={onCoreClick}
          />
        ) : (
          <ParticleOrb
            state={state}
            audioLevel={audioLevel}
            reducedMotion={reducedMotion}
            particleCount={particleCount}
            onCoreClick={onCoreClick}
          />
        )}
        <OrbitControls enableZoom={false} enablePan={false} autoRotate={false} />
      </Canvas>
    </div>
  )
}
