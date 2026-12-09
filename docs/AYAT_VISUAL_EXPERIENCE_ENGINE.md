# AYAT — Visual Experience Engine (VXE)

## Objective

Make AYAT feel premium, alive, and futuristic **without** becoming a dependency museum. Every animation is driven by real session state (`idle` → `listening` → `thinking` → `speaking` → `executing` → `completed`/`error` + emotion).

Reference catalogue curation: `docs/AYAT_FRONTEND_EFFECTS_REGISTER.md`.

## Architecture

```
AYAT FRONTEND (dashboard/web)
│
├─ VisualExperienceProvider (Zustand)
│    state · audioLevel · emotion · qualityTier · reducedMotion
│
├─ Design tokens (CSS + TS)
│    Emerald / Champagne / Ivory / status colors
│
├─ 3D Engine (KEEP)
│    Three.js · R3F · Drei · ParticleOrb · Avatar · LivingCore
│
├─ Motion Engine (CSS-first; optional Motion later)
│    CSS for state chrome · useFrame for 3D only
│
├─ Shader Engine (V2)
│    Postprocessing bloom · optional GLSL noise
│
├─ Particle Engine
│    V1: custom GPU Points sphere
│    V2: optional tsParticles backgrounds
│
├─ UI chrome
│    Existing glass OS + studied React Bits / Magic UI patterns
│
├─ Dashboard viz (V2)
│    ECharts · XYFlow agent graph
│
└─ AI conversation chrome (V2)
     Streaming text patterns from Assistant UI / AI Elements (restyled)
```

## Quality tiers

| Tier | Trigger | Effects |
|---|---|---|
| ECO | Detect-GPU low / user LOW_RESOURCE / reduced-motion | 2D fallback or ≤80 particles, no bloom, CSS only |
| BALANCED | Default | Particle orb + avatar, glass blur, soft motion |
| HIGH | Strong GPU + user opt-in | Bloom, denser particles, postprocessing |

## State → visual contract

| State | Companion | Chrome |
|---|---|---|
| idle | Slow breath, gold accent | Calm glass |
| listening | Emerald pulse, audio ring | Mic indicator live |
| thinking | Faster orbits, denser particles | Subtle shimmer on brain panel |
| speaking | Audio-reactive scale / visemes | Message stream cadence |
| executing | Gold node highlight | Tool activity pulse |
| completed | Jade confirm flash | Toast / log accent |
| error | Crimson flash | Error banner |

## Implementation rules (enforced)

1. Purpose over decoration — no ambient effects without a state binding.  
2. Lazy-load heavy scenes (`React.lazy` + dynamic import).  
3. Cap particles by tier.  
4. Honor `prefers-reduced-motion` and user toggle.  
5. One animation owner per node.  
6. Dashboard motion feeds from real APIs/events, never fake metrics.  
7. Components stay swappable behind VXE interfaces.  
8. Mobile / ECO paths always available.  
9. Tokens stay consistent (no purple/indigo AI defaults).  
10. Measure FPS/memory before promoting V2 effects.

## Phased delivery

### V1 (this branch)
- Effects register + this architecture doc  
- `src/visual/*` quality + state store  
- Custom **ParticleOrb** inside R3F core mode  
- CSS motion tokens / purpose-driven micro-interactions  
- Wire store to App companion state  

### V2
- Motion (Framer) for panel enter/exit  
- Detect-GPU tiering  
- XYFlow agent control room  
- ECharts system health (real `/api/observability/system`)  
- Optional postprocessing bloom  

### V3
- Streaming message typography  
- Optional Rive/Lottie status glyphs  
- Optional tsParticles ambient field  

## Non-goals

- Installing React Bits / Magic UI / GSAP / Babylon / Vanta wholesale  
- Marketing scroll-jacking inside the OS shell  
- Fake “neural activity” graphs  

## File map

| Path | Role |
|---|---|
| `dashboard/web/src/visual/tokens.ts` | Shared color/motion tokens |
| `dashboard/web/src/visual/quality.ts` | Tier detection helpers |
| `dashboard/web/src/visual/store.ts` | Zustand VisualExperience state |
| `dashboard/web/src/visual/ParticleOrb.tsx` | State-driven particle sphere |
| `dashboard/web/src/visual/index.ts` | Public exports |
| `docs/AYAT_FRONTEND_EFFECTS_REGISTER.md` | Full GitHub catalogue decisions |
