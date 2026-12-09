import React, { Suspense, useEffect, useMemo, useRef, useState } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { VRMLoaderPlugin, VRMUtils, type VRM } from '@pixiv/three-vrm'
import type { AyatState } from '../components/AyatCore3D'

/**
 * Optional VRM companion (AIRI / Hannah / ARPAHLS / Three-VRM patterns).
 * Loads `/os/avatars/ayat.vrm` when present; returns null when missing so procedural avatar stays default.
 * Mouth uses aa/ih/ou/ee/oh expression weights from `audioLevel` (three-vrm-lip-sync deferred — TLA breaks Vite target).
 */
export const DEFAULT_VRM_URL = '/os/avatars/ayat.vrm'

type Props = {
  url?: string
  state: AyatState
  audioLevel: number
  reducedMotion: boolean
  onLoadState?: (s: 'loading' | 'ready' | 'missing' | 'error') => void
}

function VrmScene({
  url,
  state,
  audioLevel,
  reducedMotion,
  onLoadState,
}: Props) {
  const [vrm, setVrm] = useState<VRM | null>(null)
  const group = useRef<THREE.Group>(null)

  useEffect(() => {
    let cancelled = false
    onLoadState?.('loading')
    const loader = new GLTFLoader()
    loader.register((parser) => new VRMLoaderPlugin(parser))
    loader.load(
      url || DEFAULT_VRM_URL,
      (gltf) => {
        if (cancelled) return
        const next = gltf.userData.vrm as VRM | undefined
        if (!next) {
          onLoadState?.('error')
          return
        }
        VRMUtils.removeUnnecessaryVertices(gltf.scene)
        VRMUtils.combineSkeletons(gltf.scene)
        next.scene.rotation.y = Math.PI
        setVrm(next)
        onLoadState?.('ready')
      },
      undefined,
      () => {
        if (!cancelled) {
          onLoadState?.('missing')
          setVrm(null)
        }
      },
    )
    return () => {
      cancelled = true
      setVrm(null)
    }
  }, [url, onLoadState])

  useFrame((_, delta) => {
    if (!vrm) return
    if (group.current && !reducedMotion) {
      const t = performance.now() / 1000
      const listen = state === 'listening' ? 0.03 : 0.015
      group.current.rotation.y = Math.sin(t * 0.55) * listen
      group.current.position.y = Math.sin(t * 1.1) * 0.01
    }
    if (vrm.expressionManager) {
      const open =
        state === 'speaking'
          ? Math.min(1, Math.max(audioLevel, 0.12) * 1.4)
          : state === 'happy'
            ? 0.08
            : 0
      vrm.expressionManager.setValue('aa', open)
      vrm.expressionManager.setValue('ih', open * 0.45)
      vrm.expressionManager.setValue('ou', open * 0.25)
      vrm.expressionManager.setValue('ee', open * 0.3)
      vrm.expressionManager.setValue('oh', open * 0.35)
      try {
        const smile = state === 'happy' ? 0.55 : state === 'concerned' ? 0.05 : 0.12
        vrm.expressionManager.setValue('happy', smile)
      } catch {
        /* optional */
      }
    }
    vrm.update(delta)
  })

  if (!vrm) return null
  return (
    <group ref={group} position={[0, -1.05, 0]} scale={1.05}>
      <primitive object={vrm.scene} />
    </group>
  )
}

export const VrmCompanion: React.FC<Props> = (props) => {
  const [status, setStatus] = useState<'loading' | 'ready' | 'missing' | 'error'>('loading')
  const stable = useMemo(() => props.url || DEFAULT_VRM_URL, [props.url])

  if (status === 'missing' || status === 'error') return null

  return (
    <Suspense fallback={null}>
      <VrmScene {...props} url={stable} onLoadState={setStatus} />
    </Suspense>
  )
}

export function useVrmAvailability(url = DEFAULT_VRM_URL) {
  const [ok, setOk] = useState(false)
  useEffect(() => {
    let alive = true
    fetch(url, { method: 'HEAD' })
      .then((r) => {
        if (alive) setOk(r.ok)
      })
      .catch(() => {
        if (alive) setOk(false)
      })
    return () => {
      alive = false
    }
  }, [url])
  return ok
}
