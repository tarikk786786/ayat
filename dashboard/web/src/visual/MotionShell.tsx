import React from 'react'
import { LazyMotion, domAnimation, m, AnimatePresence, useReducedMotion } from 'motion/react'
import { MotionToken } from './tokens'

/** AYAT Motion primary engine (docs: ADOPT V1). Lazy-loaded features for bundle size. */
export const AyatMotionRoot: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <LazyMotion features={domAnimation} strict>
    {children}
  </LazyMotion>
)

export const FadeSlideIn: React.FC<{
  children: React.ReactNode
  id?: string
  className?: string
  style?: React.CSSProperties
}> = ({ children, id, className, style }) => {
  const reduce = useReducedMotion()
  if (reduce) {
    return (
      <div className={className} style={style}>
        {children}
      </div>
    )
  }
  return (
    <m.div
      key={id}
      className={className}
      style={style}
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -6 }}
      transition={{ duration: MotionToken.panel / 1000, ease: [0.22, 1, 0.36, 1] }}
    >
      {children}
    </m.div>
  )
}

export const StaggerGrid: React.FC<{
  children: React.ReactNode
  className?: string
}> = ({ children, className }) => {
  const reduce = useReducedMotion()
  return (
    <m.div
      className={className}
      initial={reduce ? false : 'hidden'}
      animate="show"
      variants={{
        hidden: {},
        show: {
          transition: { staggerChildren: reduce ? 0 : 0.045 },
        },
      }}
    >
      {children}
    </m.div>
  )
}

export const StaggerItem: React.FC<{
  children: React.ReactNode
  className?: string
  style?: React.CSSProperties
}> = ({ children, className, style }) => {
  const reduce = useReducedMotion()
  return (
    <m.div
      className={className}
      style={style}
      variants={{
        hidden: reduce ? { opacity: 1 } : { opacity: 0, y: 12, scale: 0.98 },
        show: {
          opacity: 1,
          y: 0,
          scale: 1,
          transition: { duration: MotionToken.panel / 1000, ease: [0.22, 1, 0.36, 1] },
        },
      }}
      whileHover={reduce ? undefined : { y: -2, transition: { duration: MotionToken.micro / 1000 } }}
    >
      {children}
    </m.div>
  )
}

export { AnimatePresence, m }
