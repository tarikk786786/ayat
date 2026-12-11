---
name: ayat-agentic-os-frontend
description: End-to-end product design and implementation skill for AYAT's complete React/Three.js personal AI desktop OS. Use for dashboard audits, visual redesigns, reference-repository adaptation, screen architecture, agent workspaces, 3D companion integration, and frontend completion verification.
---

# AYAT Agentic OS Frontend — Product Design, Visual System, and Implementation

This is the master frontend skill for AYAT. It must be used whenever the task involves AYAT's dashboard, React frontend, 3D experience, navigation, screens, workspace layout, visual redesign, or frontend integration.

The goal is a coherent, premium, useful **personal AI assistant and agentic operating environment**, not a generic SaaS dashboard, landing page, chat box, or animation demo.

## 0. Read the product source of truth first

Before changing UI, read:

- `AGENTS.md`
- `docs/AYAT_PROJECT_BIBLE.md`
- `docs/AYAT_REQUIREMENTS_LEDGER.md`
- `AYAT_ARCHITECTURE.md`
- `PROJECT_KIT/ADAPTATION_MATRIX.md`
- `PROJECT_KIT/QUALITY_GATES.md`
- `.agents/skills/ayat-3d-frontend/SKILL.md`
- `.agents/skills/ui-ux-product-adaptation/SKILL.md`
- `.agents/skills/reference-project-research/SKILL.md`
- `.agents/skills/ayat-ui-testing/SKILL.md`

Inspect the actual app before proposing a redesign:

- React entry point and route/section map.
- Every page, workspace, floating window, panel, modal and drawer.
- Existing components and CSS/design tokens.
- Existing API calls, authenticated routes, WebSocket/event connections and backend response shapes.
- Existing avatar/core, audio-level, microphone, speaking/listening and reduced-motion state contracts.
- Current package versions and build/test scripts.

Do not infer a feature is absent merely because it is not visible on the first screen. Search for its actual implementation first.

## 1. Use the correct design and implementation tools

### Visual design tool: Onlook

Use **Onlook Desktop** as the preferred visual editor for AYAT's existing React codebase:

- Official site: https://onlook.ai/
- React workflow: https://onlook.ai/for/react
- Source: https://github.com/onlook-dev/onlook

Open the existing repository's `dashboard/web` project (not a newly generated replacement project). Use its real running React app, real components, styles and assets as the canvas. Use Onlook to inspect hierarchy, select real elements, compare design variations, refine spacing/type/layout and make visual edits that remain in the codebase.

Use a dedicated feature branch/worktree. Keep the original project untouched until changes are reviewed. Do not use mockup-only exports as the implementation.

**Agent compatibility note:** Onlook's currently documented desktop agent connections are Claude Code and ChatGPT/Codex. Do not claim that Antigravity itself is a supported connected agent. When working in Antigravity, use Onlook as the visual inspection/editing surface and Antigravity as the repository implementation, integration and verification agent.

### Coding and quality tools

- Antigravity Agent: repository-wide inspection, code changes, terminal, browser and integration work.
- Playwright: real browser interaction, visual regression and end-to-end checks.
- Existing AYAT test suite: API/auth/desktop/component contracts.
- React documentation: https://react.dev/learn and https://react.dev/reference/react
- Three.js / R3F documentation for the existing avatar and spatial UI.

Do not add a new dependency just because a reference uses it. Prefer the libraries already in `dashboard/web/package.json`. Any dependency addition requires a clear feature need, version compatibility, bundle/performance review and licence check.

## 2. Non-negotiable product design principles

1. **Product, not template.** Design for one private personal AI user. No public SaaS marketing dashboard, signup funnel, SEO pages, fake team billing or generic admin template.
2. **Useful at a glance.** The home screen should answer: What is AYAT doing? Which agents are working? What tasks need attention? Is voice active? Which models/tools are healthy? What can Tarik do next?
3. **Companion plus operating system.** The avatar is an important identity anchor, not the entire application. Do not make a giant particle sphere the main or only feature.
4. **Real state only.** No invented CPU, agent, task, provider, voice, API or integration activity. Label unavailable, disconnected, idle, blocked and unverified states honestly.
5. **Functional controls.** Every visible control must have a real behaviour, a clear disabled reason, or be removed. No decorative buttons, dead navigation or fake toggles.
6. **Depth without clutter.** Use clear hierarchy, restrained emerald/teal + champagne/gold + warm neutral palette, considered surface elevation, typography, spacing and meaningful motion. Avoid excessive neon, constant glows, random particles and border-heavy layouts.
7. **Hardware-aware.** AYAT must remain usable on a Windows PC without an NVIDIA GPU. Lazy-load expensive 3D, keep a 2D/reduced-motion fallback, avoid unnecessary continuous renders and expose a performance mode.
8. **Keep AYAT identity.** Preserve its name, creator attribution, Indian Muslim female companion identity, modest visual options, distinct Salaam/Namaste interactions, and Hindi/Urdu/Hinglish/Indian English experience.

## 3. Required application information architecture

Audit existing route/section identifiers before reorganising. Keep working deep links and state contracts. Group existing capabilities into a discoverable structure rather than stacking dozens of tiny pill buttons in two rows.

### A. Command Center

Design a real operational home screen with:

- Compact status/header area: app/backend status, current workspace, global search/command palette, theme and settings.
- Primary command/chat input always easy to reach.
- Companion panel with real avatar states and voice interaction.
- Active agents and their current assignments.
- Tasks/workflows with status, progress, due/blocked state and actions.
- Pending approvals and actionable notifications.
- Recent conversation and activity timeline.
- Model/provider and connected-tool health.
- Memory/knowledge summary.
- Real system/resource status where available.

Prioritise the content; do not fill the page with empty cards. Panels must collapse, rearrange or navigate to a meaningful detail view.

### B. AI Organisation / Agent Workspace

Do not reduce the organisation to a decorative animation. Implement useful views:

- Agent directory and specialist profiles.
- Role, responsibility, available tools and autonomy level.
- Real current state: idle, planning, running, waiting for approval, blocked, failed or completed.
- Task queue, assignments, dependencies, delegation and result review.
- Agent-to-agent handoff/event timeline based on actual events.
- Department/team grouping only where backend supports it.
- Agent detail drawer with history, inputs, outputs and logs.
- Pause/cancel/retry actions connected to backend contracts.
- Approval surface for sensitive actions.

Any office/coworker scene is a visual overview of these real agents, not a substitute for their controls or task data.

### C. Companion / 3D Experience

Integrate the existing AYAT avatar and audio contract:

- A well-proportioned humanoid/android companion as the visual focus.
- Expression, blink, gesture and lip-sync states driven by actual app/audio state.
- Honest listening, recognising, thinking, executing, speaking, interrupted and idle indicators.
- Distinct salaam and namaste gestures.
- Configurable outfit/hijab options already supported by the project.
- Voice selector and language affordance.
- Reduced motion / low-performance fallback.
- Audio-reactive core/orb can support the avatar but must never replace the whole dashboard.

Do not fake lip-sync from idle particles. Do not claim listening or speaking when the underlying service is inactive or failed.

### D. Operational workspaces

Give each existing feature a complete, consistent screen or detail view. At minimum audit and cover:

- AI Brain / model routing and provider tests.
- Voice Studio / Voice Lab.
- Memory and knowledge explorer.
- Agents and Tasks.
- Skills and Actions.
- Discover and Evolve.
- MCP and automation.
- Plugins and integrations.
- Files.
- Terminal.
- Browser.
- News.
- Logs and activity.
- Devices.
- Live Monitor / Backend Intelligence.
- Music Studio.
- Smart Home / IoT.
- API Marketplace.
- Capabilities / Perception.
- Alerts / notifications.
- Settings and security/backup.

Preserve existing working panels and routes. Where a feature is already a floating window, make its entry discoverable and its content readable. Do not add duplicate screens that compete with existing components.

## 4. Layout and visual system standards

Create or consolidate design tokens for:

- Colour roles (background, elevated surface, border, text, muted text, primary, accent, success, warning, danger).
- Typography scale and weights.
- Spacing scale.
- Radius and elevation.
- Focus/hover/pressed/disabled states.
- Motion durations and easing.
- Z-index/layer rules.
- Responsive breakpoints.

Preferred hierarchy:

- A clear primary navigation rail/sidebar with logical groups and active state.
- A compact top app bar with workspace context and global actions.
- A flexible central workspace with a page title, status/summary and task-focused content.
- A command composer that is visible and accessible without consuming the whole viewport.
- A contextual side panel for details, activity or companion information when useful.
- A restrained bottom/system status area only for genuine information.

Use a deliberate desktop-first layout at 1440×900 and 1920×1080, but support smaller laptop widths and Windows display scaling. Avoid horizontal overflow and tiny typography. Ensure primary actions remain reachable.

Do not force every screen into the same card grid. Use the right information pattern: tables for inventories, timelines for events, kanban/list for tasks, graph/diagram for relationships, forms for settings, and dashboards only for real summaries.

## 5. Reference project research and adaptation

When the user has supplied reference repositories, use `.agents/skills/reference-project-research/SKILL.md` and the project's research protocol.

For each reference, record:

- Exact repository URL and current availability.
- Relevant screen/component/interaction and source path.
- Licence and attribution.
- Maintenance and dependency fit.
- Resource/performance implications for AYAT.
- What is adapted, reused, or rejected.
- Destination in AYAT and verification evidence.

Important known references from AYAT discussions include:

- CrewSpace — AI coworkers/office and collaborative workspace.
- Atlas — departments, agent coordination and approvals.
- Mission Control variants — orchestration, task management and activity views.
- Agency — agent/workspace organisation.
- Agent Status Dashboard — agent status and task activity.
- ARPAHLS Avatar and other avatar/VRM/audio references — companion visuals and animation.
- Agno, LangGraph, Hermes Agent and CrewAI — backend/agent architecture; do not treat them as frontend templates.

These references provide different capabilities. Do not copy only a single particle animation or clone an entire repo blindly. Verify links and licence before using code or assets. Update `PROJECT_KIT/ADAPTATION_MATRIX.md` with source-to-feature mapping.

## 6. Real integration contract

For each screen/component, map:

| UI element | Required contract |
|---|---|
| Button/action | Actual handler, endpoint/tool, input and resulting UI state |
| Status indicator | Specific backend/device/provider source and freshness |
| Chart/metric | Actual data source, units, time window and empty/error state |
| Agent/task card | Real agent/task ID and supported action |
| Voice control | Actual microphone/ASR/TTS state and permission outcome |
| Settings | Persisted configuration source and validation |
| Notifications | Real event source, read/dismiss action and history |

Trace frontend requests to the correct FastAPI route and response shape. Reuse the existing authenticated API helper and auth headers. Do not bypass Bearer auth or expose tokens in rendered UI, logs, screenshots, URL query strings or diagnostics.

Add loading, empty, disconnected, permission-denied, error, retry and success states. User-visible text must explain what is happening and how to recover.

Do not rewrite backend business logic just to make a frontend demo work. If the required backend contract is missing, record the gap and implement it through the appropriate backend module with tests and approval/security semantics.

## 7. Visual iteration workflow

1. Create a feature branch/worktree and capture baseline screenshots of the existing app.
2. Inventory all screens and components before redesign.
3. Produce at least three distinct design directions for the Command Center and Agent Workspace. Compare hierarchy, readability, companion placement, navigation and information density.
4. Select one coherent direction; do not combine incompatible styles.
5. Establish shared design tokens and reusable primitives first.
6. Redesign the Command Center, then navigation shell, then Agent Workspace, Companion/Voice, and remaining operational workspaces.
7. Use Onlook on the real running React code to inspect and refine actual components. Capture before/after screenshots at consistent viewport sizes.
8. Implement code changes in the existing React/Vite project. Preserve source-of-truth components; avoid disconnected exported mockups.
9. Map every control to a backend operation or remove it.
10. Run build, accessibility, interaction, responsive, performance and end-to-end checks after each logical batch.
11. Review every screen, not just the first viewport. Fix all visual and functional issues found.
12. Update the adaptation matrix and acceptance checklist.

## 8. Accessibility, performance and responsive quality

- Keyboard navigation for all primary actions; visible focus.
- Appropriate labels/roles and semantic structure.
- Sufficient colour contrast and non-colour status cues.
- Respect `prefers-reduced-motion` and AYAT's own reduced-motion setting.
- Avoid animation when a panel is hidden or off-screen.
- Lazy-load heavy avatar/Three.js components and large workspace modules.
- Avoid redundant React renders, expensive layout effects and global listeners.
- Use requestAnimationFrame only while animation/audio state requires it; stop loops on unmount or hidden state.
- Test 100%, 125% and 150% Windows display scaling where possible.
- Handle narrow laptop windows without clipped controls.
- Keep bundle growth explainable; no large assets or dependencies without review.

Apply React best practices for component boundaries, hooks, state ownership, asynchronous requests, error handling, accessibility and render performance.

## 9. Mandatory verification

Use `.agents/skills/ayat-ui-testing/SKILL.md` and the quality gates. Run:

- `npm run build` from `dashboard/web` (includes `tsc --noEmit` and `vite build`).
- Existing frontend/backend tests relevant to each touched screen.
- Playwright tests for navigation, buttons, forms, dialogs, responsive layout and core workflows.
- Browser console/page-error capture and failed-network-request checks.
- Auth tests for protected API routes (401 unauthenticated; expected success with valid test token).
- API request/response contract checks.
- Screenshot review for every major page at the agreed viewport sizes.
- Performance/reduced-motion checks for the 3D companion and navigation.
- Regression test after the final code change.
- Confirm the generated `dashboard/static/os` assets are refreshed if this is the served production dashboard.

Do not claim visual quality from a build passing. Do not claim functionality because JSX exists. Mark every requirement:

- VERIFIED WORKING (with test/evidence)
- IMPLEMENTED, NOT VERIFIED
- PARTIAL
- BLOCKED
- NOT IMPLEMENTED

## 10. Final acceptance checklist

AYAT frontend is acceptable only when:

- It looks like a coherent premium personal AI operating environment, not a generic admin template.
- The Command Center is informative, balanced and actionable.
- Navigation is organised, discoverable and works.
- Avatar/3D companion is integrated proportionately and reflects real system/voice states.
- Agent organisation shows real profiles, tasks, activity and controls.
- All requested operational workspaces exist and contain meaningful usable interfaces.
- No large empty panels, dead buttons, fake telemetry or placeholder screens remain.
- Data/status panels are connected to real backend sources or honestly show unavailable.
- Layout works on the target Windows desktop and lower-resource hardware.
- Build and relevant tests pass, screenshots are reviewed, and remaining blockers are explicit.

Never stop after a single animation, hero section, first screen, design mockup or audit report. Implement the full frontend systematically and verify every screen.
