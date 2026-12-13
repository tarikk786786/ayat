# AYAT — Execution State (checkpoint, 2026-12-14)

Branch: `feat/ayat-master-unification-20261214` (from
`integration/ayat-mark-lviii-jarvis` @ `86d1f6a`, 22 commits ahead of
`origin/main`, **unpushed**). Destination: `FatihMakes/Mark-LVIII`.
Research clones (read-only evidence, not part of repo):
scratch `_research/ayat-old` (tarikk786786/ayat @ `5593eb8` lineage),
`_research/ayat-new` (tarikk786786/AYAT-by-google @ `5307ad7`).

## Done (this checkpoint)

- [x] Located all sources; 3 parallel read-only audits (Mark / old / new).
- [x] Baseline: hw i7-12700H, 16 GB (93% loaded), Iris Xe; venv ~340 pkgs;
  `verify_push_ready.py` FAIL → root-caused (cp1252 emoji print,
  `memory_manager.py:164`) → **fixed** via `core/paths.py:configure_console()`
  wired in `ayat_launcher.py` + `memory_manager.py`; suite **18/18 PASS**
  under default cp1252 (re-run required after commit, see Verify).
- [x] Docs: `AYAT_CURRENT_STATE_AUDIT.md`, `AYAT_CAPABILITY_INVENTORY.md`,
  `AYAT_MERGE_MATRIX.md`, `AYAT_ARCHITECTURE_DECISIONS.md` (ADR-001…011),
  `AYAT_TECHNOLOGY_RESEARCH.md`, `AYAT_TOOL_SELECTION.md`,
  `AYAT_LICENSE_AUDIT.md`, `AYAT_RESOURCE_BENCHMARK_PLAN.md`.
- [x] 92 phases recovered from `AYAT-by-google/src/data/phases92.ts` →
  `docs/AYAT_92_CAPABILITY_ROADMAP.md` (92/92 accounted; original statuses
  preserved: 37 implemented/unverified, 21 prototype, 13 in-progress,
  10 tested, 9 not-started, 1 blocked, 1 existing/needs-audit). **None
  marked DONE** — unified status stays PARTIAL until re-verified in Mark.

## In progress

- [x] Phase 0 exit verification on committed state (`5239748`):
  `verify_push_ready.py` → READY (secret scan, compileall, suite 18/18,
  `dashboard/web` build PASS). `test_desktop_startup.py` PASS
  (PyQt6 offscreen, 33 stack pages, RSS 109.56 MB).
- [ ] Quiet-machine resource baseline (idle RSS/CPU, FPS) per
  AYAT_RESOURCE_BENCHMARK_PLAN.md — baseline machine was 93% RAM-loaded.

## Blockers (need user/rights-holder decisions)

1. **License** (ADR-002): Mark = CC BY-NC 4.0; AYAT-by-google = unlicensed.
   Confirm/relicense before cross-repo code moves or commercial release.
2. **Primary shell** (ADR-004): **DECIDED 2026-12-14 — Qt primary**, `/os/`
   secondary, command-center stub dropped. Remaining: align `AYAT.spec`
   packaging + EXE smoke on the Qt path (Phase 7/10).
3. **Push permission / canonical remote — CONFLICT TO RESOLVE:** repo
   `AGENTS.md` names `tarikk786786/ayat` canonical (`main`) with
   `FatihMakes/Mark-LVIII` as upstream base, while the master directive
   names Mark-LVIII the final destination. Confirm which remote/branch
   receives this work before pushing; verify write access either way.
   Open PRs checked 2026-12-14: ayat #6 (draft), #5, #2 — none overlaps
   this branch's files (docs + console guard).
4. **Provider keys** for live voice tests (Gemini required; Sarvam/Azure
   optional) — present locally in gitignored `.env`/`api_keys.json`, not
   inspected by audit.

## Next exact actions (Phase 1 → 2)

1. Re-run gate on committed checkpoint; run `test_desktop_startup.py`.
2. ADR-003 step 1: define single conversation-engine contract doc
   (`docs/AYAT_API_CONTRACTS.md`) mapping Live/engine_pipeline/orchestrator
   modes; no behavior change yet.
3. Phase 4 prep: port Silero ONNX VAD clean-room (ADR-005), pin
   onnxruntime/huggingface_hub/openWakeWord, default OFF, recorded-audio
   FP harness script under `tools/`.
4. Correct doc overstatements: root `CAPABILITY_MATRIX.md` DONE claims,
   "9-layer vector memory" → TF-IDF truth (ADR-006), agent labels (ADR-010).

## Test results log

| When | Command | Result |
|---|---|---|
| 2026-12-14 | `verify_push_ready.py` (baseline) | FAIL `test_ayat_suite.py` (cp1252) |
| 2026-12-14 | suite + `PYTHONIOENCODING=utf-8` | PASS 18/18 |
| 2026-12-14 | suite after console fix, default cp1252 | PASS 18/18 |
| 2026-12-14 | `verify_push_ready.py` @ `5239748` | PASS — READY (incl. vite build) |
| 2026-12-14 | `test_desktop_startup.py` | PASS (RSS 109.56 MB) |
| pending | quiet-machine idle/FPS baseline, live mic/voice E2E | NOT RUN |
