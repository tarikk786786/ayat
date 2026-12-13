# Visual Experience Engine (VXE) & Avatar Architecture

## 1. Dual-Surface Companion Visuals
- **Web OS (`dashboard/web/src/components/AyatCore3D.tsx` & `dashboard/web/src/visual/`):**
  - `AyatCore3D`: Procedural R3F 3D rigged avatar (`emerald_gold`, `cream_pearl`, `royal_olive` outfits, hijab toggle, distinct `salaam` and `namaste` gestures, blink and audio-reactive jaw sync) + GLSL `LivingCoreMesh` / `ParticleOrb`.
  - `ModestCompanionPortrait`: Guaranteed-readable SVG humanoid portrait fallback/companion with blink, gaze, brow, tilt, hijab, and audio-level mouth aperture.
  - `SupportOrb`: Compact 7-state audio-reactive support orb (`SupportOrb.tsx`).
  - `VrmCompanion`: Optional runtime slot checking `/os/avatars/ayat.vrm` cleanly without bloating the base bundle.
- **Desktop PyQt6 HUD (`gui/companion_portrait.py`, `gui/support_orb.py`, `gui/motion_fx.py`, `core/avatar.py`):**
  - Native QPainter humanoid portrait (`CompanionPortraitWidget`) and 7-state `SupportOrbWidget` synchronized with desktop runtime state.

## 2. State-Driven VXE & Performance Safeguards
- `.ayat-vxe-stage` & `.ayat-vxe-meter` provide CSS-only state-reactive aura, rotating orbit ring, and live listening audio-level bars (`docs/AYAT_FRONTEND_EFFECTS_REGISTER.md`).
- **Low-Power & Accessibility:**
  - `useDocumentVisible()` sets R3F `frameloop="never"` when the browser tab is hidden.
  - `reducedMotion` sets `frameloop="demand"`, `dpr={[1, 1]}`, disables particle per-frame writes, and halts CSS animations (`@media (prefers-reduced-motion: reduce)` + `[data-ayat-reduced-motion='true']`).
  - `resolveQuality()` (`visual/quality.ts`) is safe in SSR/non-browser environments and caps DPR/particles for ECO and mid-tier hardware.
- **Honest Lip-Sync Note:** Jaw/mouth movement is driven by live audio RMS amplitude (`audioLevel`); phoneme-timed viseme synchronization is not claimed unless timing data is supplied by a TTS engine.
