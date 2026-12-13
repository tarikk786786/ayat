# AYAT — Resource Benchmark Plan (2026-12-14)

Target hardware (measured): Intel i7-12700H (20 threads), 16 GB RAM
(93% loaded at baseline — re-measure idle), Intel Iris Xe iGPU, Windows 11.
Distinguish measured vs estimated in every report; never present estimates
as measurements.

## Protocol (run on a quiet machine, record load% alongside)

1. **Startup**: cold `main.py` (offscreen Qt) and `ayat_launcher.py`
   dashboard; time-to-ready (log timestamp), peak RSS (SamplingMagic/psutil
   poll 0.5 s), idle RSS/CPU after 60 s settle.
2. **Active**: one Hinglish voice turn (recorded WAV via faster-whisper),
   one web chat stream, one browser-tool call; active RSS/CPU deltas.
3. **Rendering**: HUD orb animation FPS over UDP-less local run; `/os/`
   orb via Playwright headless (SwiftShader) labeled as such — never
   presented as Iris Xe performance.
4. **Footprint**: repo size excl. `.git`/`node_modules`; `.venv` size;
   model weights actually downloaded (list each, on-demand audit).
5. **Barge-in** (Phase 4 gate): recorded speech/music/echo corpus on this
   machine — FP/hour, FN rate, E2E interrupt latency distribution. Synthetic
   sine benchmarks (old AYAT) are latency-only evidence, never FP proof.

## Budgets (fail = block release claim)

- Idle RAM (desktop, no models loaded): ≤ 600 MB. With whisper+Silero
  loaded: ≤ 1.5 GB.
- Idle CPU: ≤ 2% average over 60 s.
- No model auto-download at import/startup; downloads only on feature use.
- Startup to interactive: ≤ 10 s on target hardware (warm disk).

## Baseline already measured (2026-12-14)

- `tools/verify_push_ready.py`: secret scan PASS, compileall PASS,
  13/14 suite checks PASS (1 FAIL = cp1252 emoji crash, since fixed → 18/18).
- Old barge-in synthetic claims (old repo, for reference only):
  VAD mean 0.37 ms/frame, E2E mean 106 ms — **not re-validated**; FP rate
  96.2% synthetic invalidates enabling (ADR-005).
- Full numeric baseline (startup/RSS/FPS) is **pending** a quiet-machine run.
