---
name: frontend-design-system
description: >-
  Audits and designs production UI, design systems, responsive states, accessibility and real backend connections. Don’t use for backend-only tasks.
---

# Frontend Design System and Product UI

## First inspect
- Existing app framework, routes, navigation, styling and design tokens.
- User personas, primary tasks and product domain.
- Existing components worth preserving.
- API contracts, loading/error states and live event sources.
- Screen sizes, accessibility and performance constraints.

## Design procedure
1. Define information architecture around user outcomes, not feature dumping.
2. Establish typography, spacing, color, elevation, borders, iconography and motion tokens.
3. Reuse and improve components before adding a parallel component library.
4. Design responsive screen states for loading, empty, success, error, offline and permission denied.
5. Connect every interactive control to a real API/action; remove decorative fake controls.
6. Ensure keyboard navigation, visible focus, semantic labels, contrast and reduced-motion support.
7. Use charts/status only when backed by real data and meaningful units.
8. Use animation/3D selectively; respect GPU/CPU and reduced-motion budgets.
9. Verify responsive layouts and main user journeys in the running app.

## Style baseline
Aim for polished, calm, human-crafted product design. Avoid generic neon gradients, noisy glassmorphism, decorative AI motifs and dashboard clutter unless explicitly requested by the brand. Maintain the target project's visual identity.

## Skill discovery
Before design work, inspect available skills for frontend design, UI/UX, design systems, accessibility and responsive design. Activate the strongest relevant skills. If not installed, use this skill and report that fact instead of inventing an external skill name.
