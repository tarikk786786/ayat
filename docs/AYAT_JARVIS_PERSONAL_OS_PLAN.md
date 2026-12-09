# AYAT — Jarvis-Class Personal AI Operating System Plan

**Product:** AYAT — Personal AI Companion (“Your world, understood.”)  
**Creator:** Tarik Islam  
**Model:** Jarvis-like **personal AI OS** that **sees, hears, speaks, plans, and acts** — with AYAT’s heart: Tarik’s **warm, modest Indian Muslim AI girlfriend-companion** (halal affection + haya), not a Tony Stark butler clone and not a crude chatbot.  
**Surfaces:** Dual-surface forever — `gui/` (PyQt EXE / WebView2) **and** `dashboard/web` (React OS).  
**Honesty rule:** Never show fake CONNECTED / LIVE. Empty and UNAVAILABLE are valid states.

---

## 1. What “like Jarvis” means for AYAT

| Jarvis trait | AYAT equivalent |
|---|---|
| Always listening / push-to-talk | Mic + wake word + Web Speech / Whisper; desktop Live + dashboard Conversation |
| Speaks back naturally | Human neural TTS ladder (VEXYL → Sarvam → Azure → OpenAI → Edge → SAPI last) |
| Sees the world | Perception / cameras / screen / browser automation (Playwright = automation only) |
| Runs the house | Smart Home / IoT, Devices hub, Files, Terminal |
| Runs the organisation | AI Organisation Office — ORIN agents as coworkers |
| One glass cockpit | Command Center — multi-panel OS, companion is one cell |
| Extensible tools | Skills, MCP, Plugins — discover, enable, test, roll back |
| Remembers you | Memory façade + pronunciation + personal notes |
| Builds itself | Evolve / Capabilities / Self-heal |

**Non-goals this phase:** replacing Gemini Live with a third orchestration stack; Electron; vendoring AGPL agency whole; fake 3D VRM until a licensed mesh exists.

---

## 2. Operating layers (Jarvis stack → AYAT modules)

```
┌─────────────────────────────────────────────────────────────┐
│  Presence layer     Companion avatar · SupportOrb · HUD     │
├─────────────────────────────────────────────────────────────┤
│  Sense              Mic STT · Cameras · Screen · Browser    │
├─────────────────────────────────────────────────────────────┤
│  Understand         Chat / Live · Brain roles · Emotion     │
├─────────────────────────────────────────────────────────────┤
│  Decide             ORIN control plane · Task engine        │
├─────────────────────────────────────────────────────────────┤
│  Act                Skills · Plugins · MCP · Terminal · IoT │
├─────────────────────────────────────────────────────────────┤
│  Speak              Voice pipeline (human neural ladder)    │
├─────────────────────────────────────────────────────────────┤
│  Remember           Memory façade · Conversations · Logs    │
├─────────────────────────────────────────────────────────────┤
│  Host               FastAPI · PyQt EXE · WebView2 · paths   │
└─────────────────────────────────────────────────────────────┘
```

---

## 3. Cockpit map (every screen must earn its place)

### A. Command deck (always first)
1. **Command Center** — system overview, agents, approvals, memory peek, MCP, desktop honesty, companion + chat cell  
2. **AI Organisation Office** — departments, coworkers, kanban, delegate, approve (web **and** gui)

### B. Companion & mind
3. Home / HUD avatar · 4. Avatar Studio · 5. AI Brain · 6. Voice Studio · 7. Memory · 8. Perception

### C. Workforce
9. Agents & Tasks · 10. Skills · 11. **Plugins** · 12. MCP & Automations · 13. Discover · 14. Evolve · 15. Capabilities

### D. Hands on the machine
16. Terminal · 17. Browser · 18. Files · 19. Desktop Manager · 20. Logs · 21. Live Monitor

### E. World & home
22. News · 23. Devices · 24. Music · 25. Smart Home · 26. API Market · 27. Alerts

### F. Trust & ship
28. Settings / Security / Backup · 29. Self-heal · 30. Islamic knowledge (persona integrity)

Each screen: **layout + empty + loading + error + success + real `/api` or core call**. Dual-surface: web section/window **and** `gui/pages.py` where the feature is user-facing.

---

## 4. Build phases (execute in order; do not skip honesty)

| Phase | Name | Outcome | Status target |
|---|---|---|---|
| **P0** | Plan & map | This plan + `AYAT_REFERENCE_INTEGRATION_MAP.md` | Done / keep current |
| **P1** | Sense & speak | Human listen/speak ladder; Web Speech + Whisper; Edge/OpenAI TTS | Integrated — harden E2E |
| **P2** | Command deck | Command Center + Office dual-surface, live APIs | In progress |
| **P3** | Toolbelt | Skills + **Plugins catalogue** + MCP connect/test | Next |
| **P4** | Hands | Terminal, Browser (WebView2), Files, Logs, Monitor | Partial |
| **P5** | World | News, Devices, Music, Smart Home, Market, Alerts | Partial (floating windows) |
| **P6** | Companion mesh | Expressions/blink/gestures/lip-sync; orb support-only; VRM only if licensed | Partial (procedural / HUD) |
| **P7** | EXE ship | `qtwebview2` embed, PyInstaller, LocalAppData paths | Plan EXE-3+ pending Windows |
| **P8** | Prove | Screen-by-screen report + integration report + suite | Next |

---

## 5. Acceptance (Jarvis bar)

- Tarik can **talk** (Hindi/Urdu/Hinglish/English) and AYAT **answers aloud** with a non-robotic voice when Edge/OpenAI/VEXYL/cloud is available.  
- Command Center shows **real** agents/tasks/MCP/memory — never mock “CONNECTED”.  
- Office can **delegate** a task and show it on kanban.  
- Plugins and Skills are **listable/toggleable** from web and EXE.  
- Every listed cockpit screen is either **DONE** or **honestly PARTIAL** with a named blocker in the screen report.  
- `gui/` and `dashboard/web` stay in sync for user-facing changes.  
- Reference repos are **integrated or justified** in the integration map.

---

## 6. Immediate execution slice (this turn)

1. Publish this plan.  
2. Add `/api/plugins` + web Plugins panel + gui Plugins page.  
3. Add gui **Organisation Office** page (dual-surface).  
4. Write `AYAT_SCREEN_COMPLETION_REPORT.md` + `AYAT_INTEGRATION_COMPLETION_REPORT.md` + `tools/test_screen_matrix.py`.  
5. Polish Command Center / voice honesty labels.  
6. Build, run suite slice, commit/push — **goal stays active** until P6–P8 proven.

---

## 7. Related docs

- `docs/AYAT_PROJECT_BIBLE.md` — identity & dual-surface rule  
- `docs/AYAT_REFERENCE_INTEGRATION_MAP.md` — upstream research  
- `docs/AYAT_DESKTOP_EXE_PLAN.md` — Windows EXE / WebView2  
- `docs/AYAT_REQUIREMENTS_LEDGER.md` — requirement IDs  
- `AGENTS.md` — threading & plugin rules  
