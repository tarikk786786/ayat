import React, { useEffect, useState } from 'react'
import type { AyatState } from '../components/AyatCore3D'

type Props = {
  state: AyatState
  audioLevel?: number
  hijab?: boolean
  gesture?: 'idle' | 'salaam' | 'namaste'
}

/**
 * Guaranteed-readable modest companion portrait (SVG).
 * Used so Command Center never looks like a particle nebula when WebGL soft-renders as a blob.
 * Expressions + lip aperture track AYAT state / audioLevel (TalkingHead-inspired, original art).
 */
export const ModestCompanionPortrait: React.FC<Props> = ({
  state,
  audioLevel = 0,
  hijab = true,
  gesture = 'idle',
}) => {
  const [blink, setBlink] = useState(false)
  useEffect(() => {
    const id = window.setInterval(() => {
      setBlink(true)
      window.setTimeout(() => setBlink(false), 140)
    }, 3200 + Math.random() * 1800)
    return () => window.clearInterval(id)
  }, [])

  const speaking =
    state === 'speaking' ? Math.max(0.12, Math.min(1, audioLevel * 1.5 + 0.25)) : state === 'happy' ? 0.08 : 0.02
  const brow = state === 'concerned' ? 8 : state === 'thinking' ? -4 : state === 'happy' ? -6 : 0
  const gaze = state === 'listening' ? 3 : state === 'thinking' ? -4 : 0
  const tilt = gesture === 'salaam' || gesture === 'namaste' ? 6 : state === 'listening' ? 2 : 0
  const accent =
    state === 'listening'
      ? '#38B889'
      : state === 'speaking'
        ? '#F7F2E7'
        : state === 'error'
          ? '#D9534F'
          : '#C5A46D'

  return (
    <div
      className="ayat-portrait"
      data-ayat-portrait="modest-humanoid"
      aria-label={`AYAT companion portrait (${state})`}
      style={{
        width: '100%',
        height: '100%',
        minHeight: 320,
        display: 'grid',
        placeItems: 'center',
        background:
          'radial-gradient(ellipse at 50% 30%, rgba(56,184,137,0.18) 0%, rgba(8,20,18,0.2) 42%, rgba(6,13,12,0.85) 100%)',
        position: 'relative',
        overflow: 'hidden',
      }}
    >
      <div
        style={{
          position: 'absolute',
          inset: '12% 18%',
          borderRadius: '50%',
          border: `1px solid ${accent}55`,
          boxShadow: `0 0 48px ${accent}22`,
          pointerEvents: 'none',
        }}
      />
      <svg
        viewBox="0 0 280 360"
        width="78%"
        height="92%"
        style={{
          maxWidth: 340,
          transform: `rotate(${tilt}deg)`,
          transition: 'transform 280ms ease',
          filter: 'drop-shadow(0 18px 28px rgba(0,0,0,0.45))',
        }}
      >
        {/* Shoulders / abaya */}
        <path
          d="M40 330 C70 250 90 220 140 215 C190 220 210 250 240 330 Z"
          fill="#103B36"
          stroke="#C5A46D"
          strokeWidth="2"
        />
        <path d="M88 250 C120 235 160 235 192 250" fill="none" stroke="#C5A46D" strokeWidth="3" />

        {/* Neck */}
        <rect x="128" y="188" width="24" height="28" rx="8" fill="#DDB494" />

        {/* Hijab / hair */}
        <ellipse cx="140" cy="128" rx="78" ry="92" fill={hijab ? '#0E221F' : '#1F1815'} />
        {hijab && (
          <>
            <path
              d="M70 140 C78 70 110 42 140 40 C170 42 202 70 210 140 C200 175 175 195 140 198 C105 195 80 175 70 140 Z"
              fill="#103B36"
              stroke="#C5A46D"
              strokeWidth="2.5"
            />
            <path d="M86 120 C110 95 170 95 194 120" fill="none" stroke="#C5A46D" strokeWidth="2" opacity="0.85" />
          </>
        )}

        {/* Face */}
        <ellipse cx="140" cy="132" rx="52" ry="62" fill="#DDB494" />

        {/* Brows */}
        <path
          d={`M108 ${112 + brow} Q122 ${106 + brow} 132 ${112 + brow}`}
          fill="none"
          stroke="#231D1A"
          strokeWidth="3"
          strokeLinecap="round"
        />
        <path
          d={`M148 ${112 + brow} Q158 ${106 + brow} 172 ${112 + brow}`}
          fill="none"
          stroke="#231D1A"
          strokeWidth="3"
          strokeLinecap="round"
        />

        {/* Eyes */}
        <ellipse cx={120 + gaze} cy="128" rx="9" ry={blink ? 1.5 : 7} fill="#F7F2E7" />
        <ellipse cx={160 + gaze} cy="128" rx="9" ry={blink ? 1.5 : 7} fill="#F7F2E7" />
        {!blink && (
          <>
            <circle cx={120 + gaze} cy="128" r="4.2" fill="#1B1918" />
            <circle cx={160 + gaze} cy="128" r="4.2" fill="#1B1918" />
            <circle cx={121.5 + gaze} cy="126.5" r="1.2" fill="#F7F2E7" opacity="0.8" />
            <circle cx={161.5 + gaze} cy="126.5" r="1.2" fill="#F7F2E7" opacity="0.8" />
          </>
        )}

        {/* Nose */}
        <path d="M140 132 L136 150 Q140 154 144 150 Z" fill="#CFA180" />

        {/* Mouth — audio reactive */}
        <ellipse
          cx="140"
          cy="168"
          rx={18 + (state === 'happy' ? 4 : 0)}
          ry={3 + speaking * 14}
          fill="#9E524D"
        />
        {speaking > 0.15 && <ellipse cx="140" cy="168" rx="10" ry={speaking * 8} fill="#3a1f1d" />}

        {/* Hands for gestures */}
        {gesture === 'salaam' && (
          <g transform="translate(78 230) rotate(-25)">
            <ellipse cx="0" cy="0" rx="14" ry="22" fill="#D8B092" />
          </g>
        )}
        {gesture === 'namaste' && (
          <g>
            <ellipse cx="118" cy="230" rx="12" ry="20" fill="#D8B092" transform="rotate(-12 118 230)" />
            <ellipse cx="162" cy="230" rx="12" ry="20" fill="#D8B092" transform="rotate(12 162 230)" />
          </g>
        )}

        <text x="140" y="348" textAnchor="middle" fill="#C5A46D" fontSize="11" fontFamily="Plus Jakarta Sans, sans-serif" letterSpacing="2">
          AYAT · {state.toUpperCase()}
        </text>
      </svg>
    </div>
  )
}
