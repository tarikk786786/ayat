# Performance & Reliability Budget (Part M)

## UI & Rendering Budgets

- **Zero External Animation Package Bloat**: `dashboard/web/` avoids heavyweight runtime motion dependencies (`motion`, `@formkit/auto-animate`) via zero-dependency CSS transitions (`MotionShell.tsx`) and VXE quality tiers.
- **Visibility-Aware 3D Rendering (`AyatCore3D.tsx` + `visual/quality.ts`)**:
  - `useDocumentVisible()` pauses Three.js `frameloop` (`"never"`) when the browser tab is hidden.
  - `ECO` mode & `prefers-reduced-motion` cap DPR (`dprMax`), scale down particle counts, and switch cleanly to lightweight 2D companion fallback (`ModestCompanionPortrait` / CSS ring).
- **Lazy Desktop & Action Loading**: `actions/` and heavy drivers (`pyautogui`, `playwright`, `faster-whisper`) use lazy module proxies (`core/lazyimport.py`) so boot stays sub-second.

## Backend Bounded Concurrency & Safety

- Bounded ring buffer and SQLite WAL-safe access in `core/event_bus.py`.
- Cooperative `threading.Event` turn cancellation (`POST /api/chat/cancel`) + fast connect timeouts (`0.6s`) for unreachable local runtimes (`Ollama`, `LM Studio`, `llama.cpp`, `vLLM`).
- Fail-closed startup/packaging smoke verification (`packaging/ayat.spec`, `packaging/build_windows.ps1`, `packaging/smoke_windows.ps1`, `.github/workflows/windows-exe.yml`).
