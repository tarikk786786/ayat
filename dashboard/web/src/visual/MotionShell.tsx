import React from 'react'

/** Pure CSS/React motion wrappers honoring prefers-reduced-motion (zero extra bundle deps). */
export const AyatMotionRoot: React.FC<{ children: React.ReactNode }> = ({ children }) => <>{children}</>

export const FadeSlideIn: React.FC<{
  children: React.ReactNode
  id?: string
  className?: string
  style?: React.CSSProperties
}> = ({ children, id, className, style }) => (
  <div key={id} className={className ? `ayat-card ${className}` : 'ayat-card'} style={style}>
    {children}
  </div>
)

export const StaggerGrid: React.FC<{
  children: React.ReactNode
  className?: string
  style?: React.CSSProperties
}> = ({ children, className, style }) => (
  <div className={className} style={style}>
    {children}
  </div>
)

export const StaggerItem: React.FC<{
  children: React.ReactNode
  className?: string
  style?: React.CSSProperties
}> = ({ children, className, style }) => (
  <div className={className} style={style}>
    {children}
  </div>
)
