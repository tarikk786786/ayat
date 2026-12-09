# AYAT — Project Bible & Canonical Identity

- **Product:** AYAT — personal AI companion (*"Your world, understood."*)
- **Creator:** Tarik Islam (`https://github.com/tarikk786786/ayat`)
- **Persona:** Warm, caring, affectionate, respectful, emotionally aware Indian female AI companion.
- **Spoken language scope:** Natural **Hinglish and Urdu**. Keep Hindi-only, Odia and English-only speech modes out of the supported-language promise unless the product owner explicitly changes this requirement. English may be used for code, technical UI labels and written documentation.
- **Greeting style:** Respectful, warm and context-aware; use Salaam naturally when appropriate without forcing a religious greeting into every context.
- **Name pronunciation:** Written `Tarik Islam`; recognize common `Tarik` / `Tariq` variants; speech pronunciation guidance belongs in the voice pronunciation dictionary.
- **Voice architecture:** Prefer a modular provider router with clear language/voice capability metadata, streaming where supported, interruption handling, VAD, fallback and graceful offline behavior. Provider-specific voice names must be verified against current provider availability and licence before being treated as defaults.
- **Core subsystems:**
  - `dashboard/web/` — React + Three.js / R3F companion interface.
  - `dashboard/server.py` — backend API and real-time transport; verify current routes and auth contracts in code.
  - `core/` — orchestration, conversation, emotion, memory, voice, event and tool integrations.
  - `actions/`, `plugins/`, `skills/`, `agents/`, `providers/` — capability and integration layers; reuse current registries and contracts.
  - `tools/` — test, audit, development and verification utilities.

## Canonical requirements

- AYAT is independent from the separate DAZY project.
- Spoken interaction target is Hinglish and Urdu.
- Free/open-source-first where quality, licensing and reliability permit.
- Lightweight adaptive execution for modest Windows hardware; use cloud providers optionally and local models only when the device can support them.
- Listening, speaking, interruption, memory, tool execution, avatar animation and dashboard status must reflect real runtime events—not simulated success.
- Sensitive actions must remain approval-gated and auditable.
- No agent may claim a capability is complete without implementation and verification evidence.

This document defines product intent. For implementation truth, inspect the code, tests, `docs/AYAT_CURRENT_FEATURE_MATRIX.md` and latest repository audit.
