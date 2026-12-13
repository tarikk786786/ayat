# AYAT — Current State Audit (2026-12-14)

Destination: `FatihMakes/Mark-LVIII` (CC BY-NC 4.0 — see §6). Local checkout
`Desktop\BIRIYANI\Mark-LVIII`, branch `feat/ayat-master-unification-20261214`
(from `integration/ayat-mark-lviii-jarvis` @ `86d1f6a`, 22 commits ahead of
`origin/main`). Working tree clean at audit start.

## 1. Sources audited

| Source | Location | State |
|---|---|---|
| Mark-LVIII (destination) | local clone above; `origin=FatihMakes/Mark-LVIII`, `ayat=tarikk786786/ayat` | 673 files excl. venv/node_modules; 151 `core/*.py`, 49 `tools/test_*.py` scripts |
| Old AYAT | `tarikk786786/ayat` cloned to scratch `_research/ayat-old` | 364 files; 345 paths shared with Mark — 211 identical, 134 diverged (mostly OLD behind). Merge-base `3c52bfa`, 21+21 commits each side |
| New AYAT-by-Google | `tarikk786786/AYAT-by-google` cloned to `_research/ayat-new` | 268 files; React 19/Vite/TS frontend (~21k LOC) + Python `ayat_runtime/` (~18.5k LOC) + Express `server.ts` |

Sibling project `Desktop\AYAT-JARVIS` (standalone FastAPI `backend/brain.py`
etc.) was noted but is **not** a source: directive forbids a second backend.

## 2. Baseline (measured 2026-12-14, this machine)

- Hardware: Intel i7-12700H (20 threads), 16.8 GB RAM, Intel Iris Xe (1 GB
  reported). At baseline RAM load was 93% — resource numbers below are
  therefore *not* idle figures.
- Runtimes: Python 3.12.13 (`.venv`, uv-managed, ~340 site-packages dirs),
  Node v24.15.0 / npm 12.2.1, `gh` 2.103.3 logged in as `tarikk786786`.
- Gate: `tools/verify_push_ready.py` → secret scan PASS, `compileall` PASS,
  13/14 suite checks PASS, **`test_ayat_suite.py` FAIL** under default cp1252
  console (`UnicodeEncodeError` on emoji `print` in
  `memory/memory_manager.py:164`). Same suite passes 18/18 with
  `PYTHONIOENCODING=utf-8`.
- **Fix applied on this branch:** `core/paths.py:configure_console()`
  (utf-8 + errors=replace on stdout/stderr), called from `ayat_launcher.py`
  and `memory/memory_manager.py` import-time. 145 emoji print sites across 17
  files needed no edits. Suite re-verified **18/18 PASS under default cp1252**
  (2026-12-14). `main.py` already had an equivalent inline guard.

## 3. Architecture as-built (Mark-LVIII)

Three brain stacks coexist — the central unification debt:

1. **Gemini Live desktop loop** in `main.py` (`JarvisLive`, 3,137 lines):
   Live socket, tool-call loop, barge-in block, memory wiring.
2. **`providers/engine_pipeline.py`** (54 KB): VAD→STT→LLM→TTS behind a
   Live-shaped interface (PipelineEngine).
3. **`core/conversation_engine.py` + `core/brain_orchestrator.py`** (17-provider
   chain, cooldowns, local-first): web/dashboard path. Routing selects
   preferred provider names; chain may not match selection (known, documented
   in `docs/AYAT_CURRENT_FEATURE_MATRIX.md`).

Frontends also triple: PyQt6 `gui/` HUD (primary desktop), `dashboard/web`
React 18 + R3F (`/os/`), `command-center/frontend` Tauri shell (only
`App.tsx`/`main.tsx`/`styles.css` — a stub, ~9,600 files are node_modules).
The packaged EXE (`AYAT.spec` → `ayat_launcher.py`) bypasses the PyQt HUD and
serves the dashboard on `127.0.0.1:8765/os/`.

## 4. Capability evidence (summary; full table in AYAT_CAPABILITY_INVENTORY.md)

| Area | Verdict | Key evidence |
|---|---|---|
| Desktop live conversation | Working (not live-verified in audit) | `main.py:599`, `core/gemini.py:200` model ladder |
| One-shot LLM + fallback ladder | Working | `core/gemini.py:168` `_LADDERS`, cooldowns |
| Web chat streaming + cooperative cancel | Working | `dashboard/server.py:2123`, `/api/chat/cancel` |
| Memory personal (JSON+lexical) | Working | `memory/memory_manager.py` — explicitly no embeddings |
| Memory facade ("9-layer") | Partial — TF-IDF dict cosine over SQLite, Fernet-encrypted; `status()` admits `local-tfidf-sqlite`. No embedding model/vector DB anywhere | `core/memory_facade.py` (617 L) |
| Voice STT | Working/Partial | Gemini Live primary; `providers/stt_whisper.py` faster-whisper |
| Voice TTS (web router) | Partial, host-gated | `core/voice_pipeline.py` VEXYL→Sarvam→Azure→Edge→OpenAI→SAPI; `NO_TTS_ENGINE` without hi/ur female voices |
| Wake word | Partial | `core/wake_word.py` openWakeWord lazy; "Hey Ayat" ONNX absent → `hey_jarvis` fallback; not in requirements.txt |
| VAD/echo/barge-in (Mark) | Working desktop / Partial web | `core/echo.py` EchoGuard; Silero optional/torch-gated in `core/human_voice/vad_silero.py` |
| Barge-in (old AYAT) | **Broken as shipped** — see §5 | `providers/vad_silero.py` ONNX + inline block in old `main.py` |
| Agents NOVA/ORIN/VESK/LUMA/KIRA/DASH/LOOP | Partial (honest stubs) | `core/orin_control_plane.py` maps 7 labels → 5 TaskEngine profiles; LUMA/LOOP admitted `general` fallback |
| Tools/actions | Working | `core/action_loader.py` auto-discovers 20 `TOOL` dicts of 24 files |
| Scheduler/routines | Working | `core/routines/engine.py` 5s tick thread, quiet hours |
| Security | Working | `core/permission_broker.py`, `core/confirm.py` unforgeable tokens, `core/secretstore.py` DPAPI fail-closed |
| Tests | Partial | 49 standalone scripts in `tools/`; no `tests/`, no pytest; `verify_push_ready.py` is the only gate |
| Deps/packaging | Partial | `requirements.txt` (no `pyproject.toml`); EXE = dashboard-only; EXE smoke still needs interactive run |

Docs-vs-code overstatements found: root `CAPABILITY_MATRIX.md` marks
everything DONE; "9-layer vector memory" is TF-IDF; "7 agents" is 5 profiles;
"strict Hinglish/Urdu" binds only the web TTS router (desktop speech accepts
~30 languages via `core/speech_languages.py`).

## 5. Old AYAT unique contribution: barge-in (do not port wholesale)

Commit `5593eb8` (2026-12-10) adds ONNX Silero VAD
(`providers/vad_silero.py`), rolling-**mean** smoothing (n=4) AND
`EchoGuard.is_user_speech()`, ≥3 consecutive frames → interrupt, plus
conversation state machine. Five synthetic benchmarks
(`barge_in_benchmark_20261210_*.json`, generator
`tools/test_barge_in_performance.py`) report plausible latency (VAD mean
0.37 ms, E2E mean 106 ms) but **catastrophic false positives: 640 FP, 96.2%
rate** (normal conversation 77 interrupts vs 3 expected; music 103 vs 0).
Old docs admit the synthetic method is unrepresentative. Mark-LVIII
deliberately keeps full-duplex barge-in disabled (`main.py` ~L1878) pending
real-hardware validation (`docs/AYAT_VOICE_BARGE_IN_AUDIT.md`).

The AYAT engineering skill (based on old mainline `5e48146`) describes a
later tuning — threshold 0.65, min_frames 5, median smoothing n=6, adaptive
noise floor, VAD reset on TTS start — which is **not verifiable in either
clone at hand**. Treat as requirements for the port, not as existing code.

## 6. New AYAT-by-Google: what it holds, license blocker

- **The original 92-phase roadmap** lives in `src/data/phases92.ts` (92
  seeds) — recovered into `docs/AYAT_92_CAPABILITY_ROADMAP.md`.
- **Language contract violation:** HEAD `c43721f` expanded spoken languages
  to Hindi/English; code allows `hinglish/hindi/english/urdu` (+ arabic in
  `server.ts`). Directive requires Hinglish/Urdu only.
- Two brains (`server.ts` inference + Python daemon), React 19 web Studio
  (22 screens claimed), vanilla Three.js orb + 2D fallback, SVG expressive
  companion portrait + emotion engine, 26 declarative skills
  (`.agents/skills/ayat-*`), CI-defined tests (17 TS + 55 Python methods).
  Its own `docs/AYAT_MARK_LVIII_EVALUATION.md` declined adopting Mark-LVIII,
  citing license.
- **License blocker (both directions):** Mark-LVIII is **CC BY-NC 4.0**
  (non-commercial, no derivatives restriction on ideas but NC on code).
  AYAT-by-google has **no LICENSE file**. Therefore: no code may be copied
  either way without a license decision from the rights holders. Concepts,
  contracts, and phase definitions may be re-implemented cleanly.
- Bundle ~6.5 MB (Monaco) — exceeds low-resource budget for the TV/old-PC
  target if adopted as-is.

## 7. Blockers & decisions needed

1. **License:** confirm Mark-LVIII may distribute under CC BY-NC 4.0, or
   obtain/compose a permissive license (e.g. MIT/Apache-2.0) with FatihMakes'
   consent before merging any code across repos. Until then: clean-room
   re-implementation only.
2. **Primary surface:** PyQt HUD vs `/os/` web vs command-center stub — the
   EXE already chose web; desktop `main.py` chose Qt. One shell must win.
3. **Brain:** three stacks must collapse behind one conversation engine
   contract (see AYAT_ARCHITECTURE_DECISIONS.md).
4. **Barge-in:** port with median smoothing (n=6), threshold 0.65,
   min_frames 5, default **OFF**, validate FP rate on recorded audio on this
   i7-12700H/Iris Xe machine before enabling.
5. **Push target:** this branch is 22 commits ahead of `origin/main`
   (unpushed). Destination `FatihMakes/Mark-LVIII` push requires write
   access — `gh` is logged in as `tarikk786786`; verify fork/permission
   before any push. Nothing is pushed by this audit.
