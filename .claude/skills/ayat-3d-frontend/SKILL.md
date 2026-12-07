---
name: ayat-3d-frontend
description: AYAT 3D AI Operating System frontend standards — Emerald & Champagne Gold design system, React Three Fiber 3D Core states, accessibility, reduced-motion, and WebGL 2D fallback.
---

# AYAT 3D Frontend Skill

## Design System
- **Background (Charcoal):** `#171A1E`
- **Primary Surface (Deep Emerald):** `#103B36` / `#122422`
- **Primary Accent (Champagne Gold):** `#C5A46D`
- **Text (Warm Ivory):** `#F7F2E7`
- **Status:** Emerald `#38B889` (OK), Amber `#D9A441` (Caution), Crimson `#D9534F` (Error)
- Avoid neon cyberpunk, generic brain icons, or fabricated telemetry.

## State-to-Animation Contract
Drive 3D Core & Avatar motion strictly from real backend/session states:
- `idle`: gentle breathing scale + slow orbital rotation
- `listening`: emerald pulse + responsive audio ring
- `thinking`: accelerated orbital particles + golden core shimmer
- `speaking`: audio-reactive scale + lip-sync drive
- `executing`: active tool/agent node highlight
- `completed` / `error`: clear visual confirmation or error state

## Performance & Accessibility
- Detect WebGL availability; provide an accessible 2D fallback when WebGL is unavailable.
- Respect `prefers-reduced-motion` and user-toggled reduced motion.
- Keep long text, tables, forms, and settings in crisp semantic HTML with keyboard navigation.
