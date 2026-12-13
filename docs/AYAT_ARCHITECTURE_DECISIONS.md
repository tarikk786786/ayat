# AYAT — Architecture Decisions (ADRs, 2026-12-14)

## ADR-001: One authoritative Python runtime (Mark-LVIII)

**Decision:** Mark-LVIII stays the sole application. Old AYAT contributes
one capability (ONNX Silero VAD + barge-in concepts). New AYAT-by-Google
contributes the 92-phase definitions and UI concepts only — its Express
gateway, Python daemon, and second brain are rejected.
**Why:** Directive §4 (one pipeline, one memory, one scheduler, one tool
registry). Three brain stacks already exist inside Mark; adding a fourth
from the new repo would worsen the core debt.
**Consequences:** New-repo screens, if adopted, must call Mark APIs
(`dashboard/server.py` routes / event bus), never their own inference.

## ADR-002: License gate blocks code porting across repos

**Decision:** No code copied from AYAT-by-Google (unlicensed) into
Mark-LVIII (CC BY-NC 4.0), and vice versa, until rights holders set terms.
Clean-room re-implementation of *behavior* is permitted.
**Why:** Copying unlicensed code creates unresolvable rights; CC BY-NC
forbids commercial use of Mark code as-is.
**Consequences:** A license decision (keep CC BY-NC vs permissive relicense
with FatihMakes' consent) is a release blocker, listed in
AYAT_EXECUTION_STATE.md. This branch adds only original code + docs.

## ADR-003: Collapse three brain stacks behind one conversation contract

**Decision:** `core/conversation_engine.py` becomes the single entry;
Gemini Live (`main.py`), `providers/engine_pipeline.py`, and the
orchestrator chain become modes/providers behind it, sharing routing,
memory, tool, and cancellation semantics.
**Why:** Audit §3: separate routing/memory/tool semantics per stack.
**Status:** Proposed — implementation is Phase 2 work, not done by audit.
Do not claim unified until `test_runtime_unification.py` + suite pass on
the collapsed path.

## ADR-004: Exactly one primary shell — Qt primary (DECIDED 2026-12-14)

**Decision:** PyQt6 HUD (`gui/`) is the primary desktop shell; `/os/` web is
the secondary dashboard/companion surface served by the same backend. The
`command-center/` Tauri stub is dropped (not a third frontend).
**Why:** EXE currently bypasses Qt (dashboard-only) while `main.py`
launches Qt — one shell must win before Phase 7.
**Decided by:** user, 2026-12-14 ("Qt primary").
**Consequences:** `AYAT.spec` / packaging must be aligned so the shipped EXE
launches the Qt HUD (with dashboard as embedded/secondary server), and the
EXE smoke test must cover the Qt path. Until packaging is aligned, the EXE
still opens the web UI — do not claim Qt-primary packaging as done.

## ADR-005: Barge-in ported improved, default OFF

**Decision:** Port old AYAT's ONNX Silero VAD (`onnx-community/silero-vad`,
MIT) consolidated into one module with Mark's `core/human_voice/vad_silero.py`.
Require EchoGuard dual-gate. Tuning (from AYAT engineering skill, to be
re-validated): threshold 0.65, median smoothing n=6, min_frames 5, adaptive
noise floor, VAD reset on TTS start/after interrupt. Default **disabled**
until false-positive rate on recorded speech/music/echo audio on target
hardware is acceptably low.
**Why:** Shipped old tuning measured 96.2% synthetic FP (640 FP). Latency
figures (VAD ~0.37 ms, E2E ~106 ms) are plausible but FP method is not
validation.
**Consequences:** Pin `onnxruntime` + `huggingface_hub` in requirements
(download-on-demand model ~2 MB). Port `test_barge_in_performance.py`
generator; add recorded-audio FP test before enabling.

## ADR-006: Memory honesty — TF-IDF, not vectors

**Decision:** Keep `memory_manager.py` (personal JSON, lexical) +
`core/memory_facade.py` (SQLite, TF-IDF token cosine, Fernet). Correct all
"9-layer vector/semantic-embedding" wording to match `status()` output
(`local-tfidf-sqlite`). No vector DB; embeddings only as future optional
provider with measured win.
**Why:** No embedding model exists anywhere in the repo; claims mislead
users and the 92-phase evidence.

## ADR-007: Language contract scoped explicitly

**Decision:** Spoken output contract = **Hinglish + Urdu only** (web TTS
router enforces; no silent English/Hindi-only fallback). Desktop
Live/Whisper auto-detect (~30 languages, `core/speech_languages.py`) is a
separate input scope and must be labeled as such. New repo's
Hindi/English widening is rejected. UI language = English.
**Why:** Directive §5.3; audit found docs conflating the two scopes.

## ADR-008: Zero-cost providers, Ollama optional never foundational

**Decision:** Provider chain = free-tier APIs (Gemini etc., user-owned keys
in DPAPI secret store) + optional local OpenAI-compatible endpoints.
Ollama is one optional provider via `core/llm_client.py`, never required.
Every provider needs health check, timeout, fallback; outage ≠ crash.
**Why:** Directive §3.1–3.2; hardware budget (i7-12700H/16 GB/Iris Xe).

## ADR-009: Console encoding guard as shared utility

**Decision:** `core.paths.configure_console()` (utf-8/replace) called by
all entrypoints. Implemented 2026-12-14; fixed the cp1252 push-gate FAIL.
**Why:** 145 emoji prints / 17 files; per-file edits would churn. Mirrors
`main.py`'s existing inline guard.

## ADR-010: Agents are profiles, not workers — until proven

**Decision:** ORIN/NOVA/VESK/LUMA/KIRA/DASH/LOOP remain control-plane
labels over TaskEngine profiles. LUMA and LOOP get real profiles or lose
their labels; no agent may bypass permission broker/confirm tokens via
another surface.
**Why:** Audit: 7 labels → 5 profiles, 2 admitted fallbacks.

## ADR-011: Tests stay script-style; no runner migration without proof

**Decision:** Keep `tools/test_*.py` standalone scripts + `verify_push_ready.py`
gate. Do not migrate to pytest without inspecting runtime and proving a
measurable win (global workflow rule). Add missing coverage (barge-in FP on
recorded audio, EXE smoke) as scripts in the same style.
**Why:** Existing suite is the regression oracle; `unittest` already used
where appropriate (new repo CI pattern is compatible, not required).
