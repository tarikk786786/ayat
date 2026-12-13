import React, { useEffect, useMemo, useRef, useState } from 'react'
import { Canvas, useFrame } from '@react-three/fiber'
import { OrbitControls } from '@react-three/drei'
import * as THREE from 'three'

export type AyatState =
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
  particleCount?: number
  onCoreClick: () => void
}

const STATE_COLORS: Record<AyatState, string> = {
  idle: '#C5A46D',
  neutral: '#C5A46D',
  calm: '#C5A46D',
  listening: '#38B889',
  thinking: '#D8BE8B',
  focused: '#D8BE8B',
  responding: '#63D2A6',
  speaking: '#F7F2E7',
  interrupted: '#E09F3E',
  happy: '#45D09E',
  excited: '#45D09E',
  curious: '#63D2A6',
  empathetic: '#38B889',
  concerned: '#D9A441',
  executing: '#C5A46D',
  completed: '#38B889',
  error: '#D9534F',
}

const PARTICLE_VERT = /* glsl */ `
  uniform float uTime;
  uniform float uAudio;
  uniform float uSpeed;
  uniform float uFreq;
  uniform float uAmp;
  uniform float uExpansion;
  attribute float aSeed;
  attribute float aRadius;
  varying float vAlpha;

  void main() {
    vec3 dir = normalize(position);
    float t = uTime * uSpeed;
    float wave = sin(dir.x * uFreq + t + aSeed * 6.2831)
               * cos(dir.y * uFreq + t * 1.18 + aSeed * 3.1415)
               * sin(dir.z * uFreq + t * 0.87);
    float breathe = sin(t * 0.9 + aSeed * 4.0) * 0.03;
    float scatter = wave * (uAmp + uAudio * 0.34);
    float r = aRadius * (1.0 + uExpansion + uAudio * 0.22 + breathe) + scatter;
    vec3 pos = dir * r;

    vec4 mvPosition = modelViewMatrix * vec4(pos, 1.0);
    gl_Position = projectionMatrix * mvPosition;
    float depthFade = clamp(1.25 - (-mvPosition.z - 2.0) * 0.16, 0.25, 1.0);
    float shimmer = 0.68 + 0.32 * sin(uTime * 2.4 + aSeed * 31.4159);
    vAlpha = depthFade * shimmer;
    gl_PointSize = clamp((14.0 + uAudio * 8.0) / max(0.8, -mvPosition.z), 1.4, 5.0);
  }
`

const PARTICLE_FRAG = /* glsl */ `
  varying float vAlpha;
  void main() {
    vec2 c = gl_PointCoord - vec2(0.5);
    float d = length(c);
    if (d > 0.5) discard;
    float soft = smoothstep(0.5, 0.06, d);
    gl_FragColor = vec4(1.0, 1.0, 1.0, soft * vAlpha * 0.92);
  }
`

function LivingCoreMesh({ state, audioLevel = 0, reducedMotion, particleCount, onCoreClick }: CoreProps) {
  const pointsRef = useRef<THREE.Points>(null)
  const count = Math.max(1200, Math.min(8000, particleCount ? particleCount * 24 : 8000))

  const { positions, seeds, radii } = useMemo(() => {
    const pos = new Float32Array(count * 3)
    const sd = new Float32Array(count)
    const rad = new Float32Array(count)
    for (let i = 0; i < count; i++) {
      const u = Math.random()
      const v = Math.random()
      const theta = 2.0 * Math.PI * u
      const phi = Math.acos(2.0 * v - 1.0)
      const r = 1.24 + (Math.random() - 0.5) * 0.28
      pos[i * 3] = r * Math.sin(phi) * Math.cos(theta)
      pos[i * 3 + 1] = r * Math.sin(phi) * Math.sin(theta)
      pos[i * 3 + 2] = r * Math.cos(phi)
      sd[i] = Math.random()
      rad[i] = r
    }
    return { positions: pos, seeds: sd, radii: rad }
  }, [])

  const uniforms = useMemo(
    () => ({
      uTime: { value: 0 },
      uAudio: { value: 0 },
      uSpeed: { value: 0.7 },
      uFreq: { value: 1.8 },
      uAmp: { value: 0.05 },
      uExpansion: { value: 0.0 },
    }),
    [],
  )

  useFrame((_, delta) => {
    const dt = Math.min(0.05, delta)
    if (!reducedMotion) {
      uniforms.uTime.value += dt
    }

    let targetSpeed = 0.65
    let targetFreq = 1.75
    let targetAmp = 0.045
    let targetExp = 0.0
    if (state === 'listening') {
      targetSpeed = 1.05
      targetFreq = 2.2
      targetAmp = 0.08
      targetExp = 0.06
    } else if (state === 'thinking' || state === 'responding' || state === 'executing') {
      targetSpeed = 2.15
      targetFreq = 3.4
      targetAmp = 0.13
      targetExp = 0.02
    } else if (state === 'speaking') {
      targetSpeed = 1.65
      targetFreq = 2.8
      targetAmp = 0.11
      targetExp = 0.05
    } else if (state === 'interrupted' || state === 'error') {
      targetSpeed = 2.4
      targetFreq = 4.0
      targetAmp = 0.14
      targetExp = -0.04
    }

    const speechDrive = state === 'speaking' ? Math.max(audioLevel, 0.12) : state === 'listening' ? audioLevel : 0
    uniforms.uAudio.value = THREE.MathUtils.lerp(uniforms.uAudio.value, speechDrive, dt * 10)
    uniforms.uSpeed.value = THREE.MathUtils.lerp(uniforms.uSpeed.value, reducedMotion ? 0.08 : targetSpeed, dt * 5)
    uniforms.uFreq.value = THREE.MathUtils.lerp(uniforms.uFreq.value, targetFreq, dt * 5)
    uniforms.uAmp.value = THREE.MathUtils.lerp(uniforms.uAmp.value, reducedMotion ? 0.01 : targetAmp, dt * 5)
    uniforms.uExpansion.value = THREE.MathUtils.lerp(uniforms.uExpansion.value, targetExp, dt * 6)

    if (pointsRef.current && !reducedMotion) {
      pointsRef.current.rotation.y += dt * (state === 'thinking' ? 0.28 : 0.12)
      pointsRef.current.rotation.x += dt * 0.035
    }
  })

  return (
    <points ref={pointsRef} onClick={onCoreClick}>
      <bufferGeometry>
        <bufferAttribute attach="attributes-position" count={count} array={positions} itemSize={3} />
        <bufferAttribute attach="attributes-aSeed" count={count} array={seeds} itemSize={1} />
        <bufferAttribute attach="attributes-aRadius" count={count} array={radii} itemSize={1} />
      </bufferGeometry>
      <shaderMaterial
        vertexShader={PARTICLE_VERT}
        fragmentShader={PARTICLE_FRAG}
        uniforms={uniforms}
        transparent
        depthWrite={false}
        blending={THREE.AdditiveBlending}
      />
    </points>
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
      handRef.current.position.y = -0.76 + (gesture !== 'idle' ? Math.sin(t * 2.4) * 0.025 : 0)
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

    // Expressive eyebrows (capsuleGeometry is vertical by default, so horizontal base is +-1.48 rad)
    const browRaise = state === 'happy' ? 0.025 : state === 'listening' ? 0.015 : state === 'concerned' ? -0.015 : 0
    const browTilt = state === 'concerned' ? 0.14 : state === 'thinking' ? -0.1 : 0
    if (leftBrowRef.current && rightBrowRef.current) {
      leftBrowRef.current.position.y = THREE.MathUtils.lerp(leftBrowRef.current.position.y, 0.23 + browRaise, dt * 6)
      rightBrowRef.current.position.y = THREE.MathUtils.lerp(rightBrowRef.current.position.y, 0.23 + browRaise, dt * 6)
      leftBrowRef.current.rotation.z = THREE.MathUtils.lerp(leftBrowRef.current.rotation.z, 1.48 + browTilt, dt * 6)
      rightBrowRef.current.rotation.z = THREE.MathUtils.lerp(rightBrowRef.current.rotation.z, -1.48 - browTilt, dt * 6)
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
      <mesh ref={haloRef} position={[0, 0.1, -0.6]}>
        <torusGeometry args={[1.18, 0.014, 12, 72]} />
        <meshStandardMaterial color={accent} emissive={accent} emissiveIntensity={0.45} metalness={0.75} roughness={0.25} />
      </mesh>

      {/* Modest Hijab Drape, Neck & Layered Gold-Trimmed Shawl */}
      <mesh position={[0, -0.58, -0.02]}>
        <cylinderGeometry args={[0.19, 0.23, 0.36, 24]} />
        <meshStandardMaterial color="#D4A687" roughness={0.58} />
      </mesh>
      <mesh position={[0, -1.24, -0.06]}>
        <cylinderGeometry args={[0.54, 1.15, 1.08, 36]} />
        <meshStandardMaterial color={palette.drape} roughness={0.68} metalness={0.12} />
      </mesh>
      {/* Draped hijab collar fold + gold border */}
      <mesh position={[0, -0.68, 0.02]} rotation={[Math.PI / 2.2, 0, 0]}>
        <torusGeometry args={[0.42, 0.13, 18, 48]} />
        <meshStandardMaterial color={palette.drape} roughness={0.68} />
      </mesh>
      <mesh position={[0, -0.76, 0.06]} rotation={[Math.PI / 2.25, 0, 0]}>
        <torusGeometry args={[0.53, 0.018, 12, 48]} />
        <meshStandardMaterial color={palette.trim} metalness={0.85} roughness={0.22} />
      </mesh>

      {/* Graceful Draped Sleeve + Hand for Salaam / Namaste */}
      {gesture !== 'idle' && (
        <group ref={handRef} position={[gesture === 'salaam' ? -0.14 : 0, -0.76, 0.44]}>
          {gesture === 'salaam' ? (
            <group rotation={[0.18, 0.12, -0.42]}>
              <mesh position={[0.08, -0.14, -0.04]} rotation={[0, 0, -0.2]}>
                <cylinderGeometry args={[0.075, 0.095, 0.28, 16]} />
                <meshStandardMaterial color={palette.drape} roughness={0.68} />
              </mesh>
              <mesh position={[0.04, -0.01, -0.02]} rotation={[Math.PI / 2, 0, 0]}>
                <torusGeometry args={[0.078, 0.012, 10, 24]} />
                <meshStandardMaterial color={palette.trim} metalness={0.85} roughness={0.22} />
              </mesh>
              <mesh position={[0, 0.08, 0.01]} scale={[0.9, 1.25, 0.45]}>
                <sphereGeometry args={[0.068, 16, 16]} />
                <meshStandardMaterial color="#D6A989" roughness={0.52} />
              </mesh>
            </group>
          ) : (
            <group>
              <mesh position={[-0.045, 0, 0]} rotation={[0.15, 0, -0.18]} scale={[0.7, 1.3, 0.45]}>
                <sphereGeometry args={[0.068, 16, 16]} />
                <meshStandardMaterial color="#D6A989" roughness={0.52} />
              </mesh>
              <mesh position={[0.045, 0, 0]} rotation={[0.15, 0, 0.18]} scale={[0.7, 1.3, 0.45]}>
                <sphereGeometry args={[0.068, 16, 16]} />
                <meshStandardMaterial color="#D6A989" roughness={0.52} />
              </mesh>
            </group>
          )}
        </group>
      )}

      <group ref={headGroup} position={[0, 0.08, 0]}>
        {/* Configurable Hijab Outer Frame vs Natural Hair Crown */}
        <mesh position={[0, 0.06, -0.24]} scale={[1.05, 1.17, 0.9]}>
          <sphereGeometry args={[0.78, 36, 36]} />
          <meshStandardMaterial color={hijab ? palette.drape : '#1F1815'} roughness={0.72} />
        </mesh>
        {/* Gold Hijab Trim */}
        {hijab && (
          <mesh position={[0, 0.03, 0.24]} rotation={[0.05, 0, 0]} scale={[0.94, 1.1, 0.9]}>
            <torusGeometry args={[0.61, 0.016, 12, 48]} />
            <meshStandardMaterial color={palette.trim} metalness={0.85} roughness={0.22} />
          </mesh>
        )}

        {/* Sculpted Face */}
        <mesh position={[0, 0.02, 0.15]} scale={[0.86, 1.05, 0.91]}>
          <sphereGeometry args={[0.65, 36, 36]} />
          <meshStandardMaterial color="#DDA988" roughness={0.52} metalness={0.03} />
        </mesh>

        {/* Soft Cheek Warmth */}
        <mesh position={[-0.27, -0.07, 0.62]} scale={[1.3, 0.8, 0.4]}>
          <sphereGeometry args={[0.075, 14, 14]} />
          <meshStandardMaterial color="#D98E7C" roughness={0.75} transparent opacity={0.32} />
        </mesh>
        <mesh position={[0.27, -0.07, 0.62]} scale={[1.3, 0.8, 0.4]}>
          <sphereGeometry args={[0.075, 14, 14]} />
          <meshStandardMaterial color="#D98E7C" roughness={0.75} transparent opacity={0.32} />
        </mesh>

        {/* Subtle Nose Bridge */}
        <mesh position={[0, -0.01, 0.72]} rotation={[0.18, 0, 0]}>
          <capsuleGeometry args={[0.026, 0.11, 8, 12]} />
          <meshStandardMaterial color="#CE9776" roughness={0.55} />
        </mesh>

        {/* Arched Eyebrows */}
        <mesh ref={leftBrowRef} position={[-0.2, 0.23, 0.68]} rotation={[0, 0, 1.48]}>
          <capsuleGeometry args={[0.012, 0.12, 6, 12]} />
          <meshStandardMaterial color="#231B18" roughness={0.6} />
        </mesh>
        <mesh ref={rightBrowRef} position={[0.2, 0.23, 0.68]} rotation={[0, 0, -1.48]}>
          <capsuleGeometry args={[0.012, 0.12, 6, 12]} />
          <meshStandardMaterial color="#231B18" roughness={0.6} />
        </mesh>

        {/* Eyes: Sclera + Iris + Catchlight + Eyelid */}
        <mesh position={[-0.2, 0.12, 0.65]} scale={[1.3, 0.78, 0.65]}>
          <sphereGeometry args={[0.064, 16, 16]} />
          <meshStandardMaterial color="#FAF6EE" roughness={0.22} />
        </mesh>
        <mesh position={[0.2, 0.12, 0.65]} scale={[1.3, 0.78, 0.65]}>
          <sphereGeometry args={[0.064, 16, 16]} />
          <meshStandardMaterial color="#FAF6EE" roughness={0.22} />
        </mesh>
        <mesh ref={leftPupilRef} position={[-0.2, 0.12, 0.692]}>
          <sphereGeometry args={[0.036, 16, 16]} />
          <meshStandardMaterial color="#241914" emissive={accent} emissiveIntensity={0.22} roughness={0.2} />
        </mesh>
        <mesh ref={rightPupilRef} position={[0.2, 0.12, 0.692]}>
          <sphereGeometry args={[0.036, 16, 16]} />
          <meshStandardMaterial color="#241914" emissive={accent} emissiveIntensity={0.22} roughness={0.2} />
        </mesh>
        {/* Specular eye catchlights */}
        <mesh position={[-0.185, 0.135, 0.722]}>
          <sphereGeometry args={[0.01, 8, 8]} />
          <meshBasicMaterial color="#FFFFFF" />
        </mesh>
        <mesh position={[0.215, 0.135, 0.722]}>
          <sphereGeometry args={[0.01, 8, 8]} />
          <meshBasicMaterial color="#FFFFFF" />
        </mesh>
        <mesh ref={leftLidRef} position={[-0.2, 0.155, 0.685]} scale={[1, 0.08, 1]}>
          <boxGeometry args={[0.15, 0.1, 0.05]} />
          <meshStandardMaterial color="#CE9776" roughness={0.58} />
        </mesh>
        <mesh ref={rightLidRef} position={[0.2, 0.155, 0.685]} scale={[1, 0.08, 1]}>
          <boxGeometry args={[0.15, 0.1, 0.05]} />
          <meshStandardMaterial color="#CE9776" roughness={0.58} />
        </mesh>

        {/* Sculpted Expressive Lips */}
        <mesh ref={upperLipRef} position={[0, -0.195, 0.705]} rotation={[0, 0, Math.PI / 2]}>
          <capsuleGeometry args={[0.014, 0.12, 8, 12]} />
          <meshStandardMaterial color="#B5625D" roughness={0.38} />
        </mesh>
        <mesh ref={lowerLipRef} position={[0, -0.22, 0.702]} rotation={[0, 0, Math.PI / 2]}>
          <capsuleGeometry args={[0.016, 0.1, 8, 12]} />
          <meshStandardMaterial color="#A8544F" roughness={0.38} />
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

function useDocumentVisible(): boolean {
  const [visible, setVisible] = useState(
    () => typeof document === 'undefined' || document.visibilityState === 'visible',
  )

  useEffect(() => {
    if (typeof document === 'undefined') return
    const update = () => setVisible(document.visibilityState === 'visible')
    document.addEventListener('visibilitychange', update)
    update()
    return () => document.removeEventListener('visibilitychange', update)
  }, [])

  return visible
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
  const pageVisible = useDocumentVisible()
  const dprMax = reducedMotion ? 1 : particleCount > 300 ? 1.5 : particleCount <= 64 ? 1 : 1.25

  if (!webglOk) {
    return (
      <button
        type="button"
        className="ayat-vxe-fallback"
        data-ayat-state={state}
        data-ayat-reduced-motion={reducedMotion ? 'true' : 'false'}
        onClick={onCoreClick}
        aria-label={`AYAT ${state}`}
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
          transform: !reducedMotion && state === 'speaking' ? `scale(${1 + audioLevel * 0.08})` : 'scale(1)',
          transition: reducedMotion ? 'none' : 'transform 80ms ease-out',
        }}
      >
        <span style={{ fontSize: 22, letterSpacing: 6, fontWeight: 600 }}>AYAT</span>
        <span style={{ fontSize: 11, color: STATE_COLORS[state], marginTop: 8, textTransform: 'uppercase' }}>{state}</span>
      </button>
    )
  }

  const meterLevel = Math.max(0, Math.min(1, audioLevel))
  const meterFactors = [0.42, 0.68, 0.9, 1, 0.76, 0.58, 0.36]

  return (
    <div
      className="ayat-vxe-stage"
      data-ayat-vxe="companion"
      data-ayat-state={state}
      data-ayat-mode={mode === 'avatar' ? 'humanoid' : mode}
      data-ayat-reduced-motion={reducedMotion ? 'true' : 'false'}
      style={{ background: mode === 'core' ? '#000000' : 'transparent' }}
    >
      <div className="ayat-vxe-meter" aria-hidden="true">
        {meterFactors.map((factor, index) => (
          <i
            key={index}
            style={{
              transform: `scaleY(${0.12 + meterLevel * factor})`,
              transitionDelay: `${index * 12}ms`,
            }}
          />
        ))}
      </div>
      <Canvas
        className="ayat-vxe-canvas"
        camera={{ position: [0, mode === 'core' ? 0 : 0.18, mode === 'core' ? 3.55 : 3.65], fov: 42 }}
        dpr={[1, dprMax]}
        frameloop={!pageVisible ? 'never' : reducedMotion ? 'demand' : 'always'}
        gl={{
          antialias: particleCount > 64 && !reducedMotion,
          powerPreference: particleCount <= 64 ? 'low-power' : 'default',
          alpha: mode !== 'core',
        }}
      >
        {mode === 'core' && <color attach="background" args={['#000000']} />}
        <ambientLight intensity={0.45} />
        <hemisphereLight args={['#FFF7E8', '#0D2622', 0.7]} />
        <directionalLight position={[2.5, 3.5, 4]} intensity={1.8} color="#FFF8EC" />
        <directionalLight position={[-2.5, 1.5, 2.5]} intensity={0.75} color="#38B889" />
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
          <LivingCoreMesh state={state} audioLevel={audioLevel} reducedMotion={reducedMotion} particleCount={particleCount} onCoreClick={onCoreClick} />
        )}
        {!reducedMotion && particleCount > 64 && <OrbitControls enableZoom={false} enablePan={false} autoRotate={false} />}
      </Canvas>
    </div>
  )
}
