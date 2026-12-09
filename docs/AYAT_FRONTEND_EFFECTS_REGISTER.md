# AYAT — Frontend Effects & Library Register

**Purpose:** Curate the “ultimate” GitHub visual-effects catalogue into an adoptable system for AYAT — without installing overlapping engines.  
**Brand constraints:** Emerald `#103B36` · Champagne Gold `#C5A46D` · Warm Ivory `#F7F2E7` · Charcoal `#171A1E`. No purple cyberpunk defaults.  
**Baseline stack already in repo:** React 18 · Vite · Three.js · React Three Fiber · Drei · Lucide · glass CSS tokens.

## Decision legend

| Decision | Meaning |
|---|---|
| **KEEP** | Already in AYAT — extend, do not replace |
| **ADOPT (phase)** | Install when that phase starts |
| **STUDY** | Read patterns / copy MIT-safe ideas; do not add as dependency yet |
| **EVALUATE** | Prove a gap first |
| **REJECT** | Overlap, license risk, too heavy, or brand clash |

## 1. Master component libraries

| Repo | Decision | Notes |
|---|---|---|
| React Bits | STUDY → selective ADOPT V1 | Huge catalogue; **MIT + Commons Clause** — check before shipping copies; study text/cursor/background patterns |
| Magic UI | STUDY | Premium landing patterns; extract tokens/motion recipes into AYAT CSS |
| Motion Primitives | EVALUATE | Prefer one Motion stack |
| Animate UI | STUDY | Menus/dialogs — later chrome polish |
| Cult UI / Kokonut UI | STUDY | Dashboard motifs only if brand-fit |
| shadcn/ui | EVALUATE (V2) | Strong primitives; would need Tailwind + Radix — big style shift |
| Origin UI / DaisyUI / UI Layouts | STUDY / REJECT Daisy as default | Daisy theme system fights AYAT palette |

## 2. 3D engines

| Repo | Decision | Notes |
|---|---|---|
| Three.js | KEEP | Foundation |
| React Three Fiber | KEEP | Foundation |
| Drei | KEEP | Sparkles, controls, helpers |
| Babylon.js / PlayCanvas | REJECT (for now) | Second engine = double cost |
| PixiJS / OGL | EVALUATE | Only if 2D HUD overlays need GPU beyond CSS |
| Postprocessing | ADOPT V2 | Bloom/glow for companion orb — lazy |
| Theatre.js | EVALUATE | Cinematic timelines for onboarding only |
| Detect GPU | ADOPT V1 | Quality tiers (ECO/BALANCED/HIGH) |
| React Spline | REJECT default | External authoring lock-in |
| React Spring | EVALUATE | Prefer Motion **or** Spring, not both |

## 3. Particles / AI orbs

| Repo | Decision | Notes |
|---|---|---|
| Custom R3F Points orb | **ADOPT V1 (first)** | Built in-tree — brand-owned, state-driven |
| Voice Blobs | STUDY | Organic blob morph ideas |
| tsParticles | EVALUATE V2 | Background fields only if custom orb insufficient |
| Particles.js | REJECT | Legacy; prefer tsParticles or custom |
| Vanta.js | REJECT | Generic backgrounds; brand clash risk |
| Drei Points / Sparkles | KEEP | Already used |
| GLSL experiments | STUDY → ADOPT V2 shaders | After Detect-GPU gates |

## 4. Shaders / glass / liquid

| Repo | Decision | Notes |
|---|---|---|
| Existing `ayat-glass` CSS | KEEP | Primary glassmorphism |
| ShaderGradient | STUDY | Optional hero gradients under ECO=off |
| Postprocessing | ADOPT V2 | Cinematic bloom |
| GLSLify / Noise / Canvas | STUDY | Custom shader modules |
| Leva | ADOPT (dev only) | Tuning scenes, never ship in prod UI |
| Canvas UI | EVALUATE | WebGL over HTML — high complexity |

## 5. Fluid / interactive backgrounds

| Repo | Decision | Notes |
|---|---|---|
| WebGL Fluid Simulation | EVALUATE showcase only | Too heavy for always-on OS chrome |
| Use Gesture | ADOPT V2 | Drag/window gestures |
| Sketch Three.js / R3F Utils | STUDY | Creative utilities |

## 6. Motion engines (pick one primary)

| Repo | Decision | Notes |
|---|---|---|
| Motion (Framer Motion) | EVALUATE V2 | Only if CSS transitions are insufficient; not installed in current package set |
| GSAP (+ ScrollTrigger) | EVALUATE V2 | Complex cinematic sequences only |
| Anime.js / Mo.js / Popmotion | REJECT default | Overlap with Motion |
| React Spring | EVALUATE | Alternative to Motion — choose one |
| AutoAnimate | ADOPT V2 | List layout transitions |
| Lenis | EVALUATE | Smooth scroll if marketing pages appear |
| Theatre.js / Tween.js | EVALUATE | Timeline / low-level |

**Rule:** One engine owns a given DOM/WebGL node. Motion for UI; R3F `useFrame` for 3D; GSAP only for scripted scenes.

## 7. Text / typography

| Repo | Decision | Notes |
|---|---|---|
| React Bits text FX | STUDY | Scramble/split — implement AYAT-branded variants |
| SplitType | EVALUATE | If streaming transcript needs split |
| GSAP / Anime text | REJECT until GSAP adopted |
| Vivus | EVALUATE | SVG logo draw-on for splash |

Fonts already: Plus Jakarta Sans · Cormorant Garamond · JetBrains Mono.

## 8. Icons / micro-interactions

| Repo | Decision | Notes |
|---|---|---|
| Lucide | KEEP | Current icon system |
| Phosphor | REJECT | Duplicate set |
| Lottie / DotLottie | EVALUATE V2 | Success/error flourishes |
| Rive React | EVALUATE V2 | Interactive status glyphs |
| Animate.css | REJECT | Prefer Motion + CSS tokens |
| Live2D Widget | REJECT | Conflicts with modest avatar direction |

## 9. Cursor / hover

| Repo | Decision | Notes |
|---|---|---|
| React Bits magnetic/spotlight | STUDY → custom CSS/Motion | Keep accessible focus rings |
| Use Gesture | ADOPT V2 | |
| Codrops demos | STUDY only | Not dependencies |

## 10. Scroll / cinematic site

| Repo | Decision | Notes |
|---|---|---|
| GSAP ScrollTrigger / Locomotive / ScrollReveal | DEFER | AYAT OS is app chrome, not marketing scroll-story (unless landing page added) |

## 11. Dashboards / graphs

| Repo | Decision | Notes |
|---|---|---|
| ECharts or Recharts | ADOPT V2 (pick one) | Prefer **ECharts** for density; Recharts if React-first simplicity wins |
| XYFlow / React Flow | ADOPT V2 | Agent/tool execution graphs |
| Visx / Nivo / D3 / G6 / Deck.gl | EVALUATE | Only for specialized views |
| AntV G6 | EVALUATE | Network maps |

## 12. AI chat / agent UI kits

| Repo | Decision | Notes |
|---|---|---|
| Assistant UI / AI Elements | STUDY → selective ADOPT V2 | Patterns for streaming messages — keep AYAT glass shell |
| CopilotKit | EVALUATE | Product coupling risk |
| LangGraph Studio / Flowise / n8n UIs | STUDY | Visualization metaphors, not embeds |
| Langfuse UI | EVALUATE | Observability — backend-first |

## 13. Canvas workspaces

| Repo | Decision | Notes |
|---|---|---|
| tldraw / Excalidraw | EVALUATE | Whiteboard module later |
| Fabric / Konva | EVALUATE | 2D canvas tools |
| XYFlow | ADOPT V2 | Agent control room |

## 14. Characters / tracking

| Repo | Decision | Notes |
|---|---|---|
| Current R3F avatar | KEEP | Modest hijab-capable companion |
| MediaPipe / Human / TF.js | EVALUATE | Optional desktop vision — not always-on web |
| Three-VRM / Live2D Cubism | REJECT default | Brand/persona mismatch unless user opts in |

## 15. Tooling / state / styling

| Repo | Decision | Notes |
|---|---|---|
| Zustand | **ADOPT V1** | VisualExperience + UI state |
| Tailwind | EVALUATE | Current CSS variables work; Tailwind is optional |
| Radix / Ariakit | EVALUATE with shadcn path |
| Mantine | REJECT | Heavy alternate design system |
| Jotai | REJECT if Zustand adopted |
| Remotion / p5 | EVALUATE | Marketing/video only |

## Licensing callouts

- **React Bits:** MIT + Commons Clause — commercial redistribution of the package may be restricted; prefer studying patterns or verifying license before vendoring.
- Creative WebGL demos often restrict asset reuse — check each LICENSE.
- Prefer MIT/Apache-2.0 for production deps already in AYAT policy.

## Install budget (do not exceed without review)

| Phase | Allowed new deps (max) |
|---|---|
| V1 | `zustand`, optional `detect-gpu`, optional `motion` |
| V2 | One of `{echarts, recharts}` + `@xyflow/react` + optional `@react-three/postprocessing` |
| V3 | Lottie/Rive **or** tsParticles — not both unless measured |


## 16. New animation and avatar research (2026-12-09)

| Repository | Decision | AYAT application |
|---|---|---|
| [Avatoon](https://github.com/khaledalam/avatoon) | STUDY / prototype behind adapter | R3F viseme timelines, head motion, blink and gesture API; requires a GLB with morph targets. Current procedural avatar is not a morph-target rig. |
| [Talking Avatar](https://github.com/interviewflowai/talking-avatar) | STUDY / prototype only | Small browser viseme model and audio-driven mouth movement. Its README says English-trained and face-only; do not treat it as Hinglish/Urdu-ready without a benchmark. |
| [Three VFX](https://github.com/mustache-dev/Three-VFX) | DEFER | GPU particle/VFX work is WebGPU-first with fallback constraints; AYAT currently uses WebGL R3F. Do not add a second renderer before measured need. |
| [Nachi](https://github.com/reifier-k/nachi) | REJECT for production now | Explicitly experimental and not production-ready; WebGPU/Three version constraints. |
| [React Three Fiber](https://github.com/pmndrs/react-three-fiber) | KEEP | Existing scene ownership and animation loop. |
| [Motion](https://github.com/motiondivision/motion) | EVALUATE after package-lock/build check | Use only for DOM panels and transitions if CSS no longer meets requirements; never animate the same node from CSS, Motion and GSAP at once. |

### VXE animation contract

- All effects are bound to real AyatState / backend events. Never infer execution or success from animation alone.
- idle: low-amplitude breathing and occasional blink; no constant high-frequency particle work.
- listening: green ring pulse and input meter driven by actual microphone RMS.
- thinking: slow gold orbit and subtle gaze/head pose.
- speaking: audio-level or timed viseme-driven mouth movement; do not fake word-level lip-sync from a sine wave.
- executing: highlight the real active tool/task node and show elapsed time from backend events.
- completed: brief success flash only after verified completion.
- interrupted: stop mouth/audio animation immediately and transition to listening/idle.
- error: restrained error pulse plus readable error details; no alarm animation loop.
- reducedMotion and ECO: static scene, no perpetual orbit, CSS transitions near-zero, no unnecessary useFrame buffer updates.
- The new stage ring/meter is a lightweight VXE layer; meter amplitude must come from real audio level, not a random generator.
- Future facial rig work must use one animation owner per morph target: blink, viseme, expression and gaze weights must not overwrite one another.

### Avatar upgrade phases

1. VXE stage (implemented on upgrade branch): state-specific aura/orbit, listening meter, reduced-motion CSS behavior and 2D fallback states.
2. Audio-synced face: replace sine-wave jaw approximation with provider viseme timestamps or a local audio-to-viseme model; keep a graceful RMS fallback.
3. Expression blend layer: blend idle/listening/thinking/caring/happy/concerned expressions with explicit weights; no expression writes to blink-owned channels.
4. Gesture library: short, interruptible, state-triggered upper-body gestures; no constant animation when idle.
5. Rig upgrade: evaluate a properly licensed GLB/GLTF with blendshapes and animation clips; preserve modest outfit/hijab options and current procedural fallback.
6. Adaptive renderer: only evaluate WebGPU VFX/postprocessing after actual device/FPS measurements; retain WebGL and 2D fallbacks.
