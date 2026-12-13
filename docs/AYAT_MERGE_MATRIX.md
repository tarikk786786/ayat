# AYAT — Merge Matrix (2026-12-14)

Legend: **Keep** = Mark-LVIII implementation stays authoritative.
**Port** = move capability from old AYAT, improved. **Re-implement** =
clean-room from new AYAT concepts (license: Mark CC BY-NC 4.0, new repo
unlicensed — no code copying either way without rights-holder decision).
**Drop** = do not carry forward.

| Capability | Mark-LVIII | Old AYAT | New AYAT-by-Google | Decision |
|---|---|---|---|---|
| Primary runtime / entrypoint | `main.py` + `ayat_launcher.py` | fork of same | `server.ts` + `ayat_runtime/` | **Keep Mark.** Drop new gateway/daemon (second brain). |
| Brain / provider routing | 3 stacks (Live, engine_pipeline, conversation_engine) | same 3, older | Python `llm_router` + TS inference | **Keep Mark**, collapse to one engine contract; optional providers only, Ollama never foundation. |
| Desktop HUD | PyQt6 `gui/` (working) | same | Qt WebEngine shell over web | **Keep Mark Qt** unless web-shell decision reverses it — ONE shell only. |
| Web dashboard `/os/` | React18+R3F+Three (working) | older copy | React19 Studio, 22 screens, ~6.5 MB bundle | **Keep Mark `/os/`** as API host; **Re-implement** best Studio screens/portrait concepts only if shell budget allows. Drop command-center stub. |
| Companion portrait | Qt native (`gui/companion_portrait.py`) | same | SVG portrait + 20-emotion engine | **Keep Qt** for desktop; **Re-implement** emotion presets in Qt if wanted. |
| 3D orb/VXE | R3F `AyatCore3D.tsx` | — | vanilla Three + 2D fallback | **Keep Mark**, retain software-GL→2D fallback (Iris Xe target). |
| Voice pipeline core | `core/voice_pipeline.py`, `voice_router.py` | older | `ayat_runtime/voice/` | **Keep Mark.** |
| Silero VAD ONNX | torch-gated stub (`core/human_voice/vad_silero.py`) | **real ONNX** `providers/vad_silero.py` | config only | **Port** old ONNX wrapper; consolidate with Mark stub; pin `onnxruntime`, `huggingface_hub`. |
| Barge-in | cooperative cancel only (deliberate) | full-duplex, 96.2% synthetic FP | state machine, `hardware_verified=False` | **Port improved** per skill spec (median n=6, thr 0.65, min_frames 5, adaptive floor, VAD reset; default OFF) + recorded-audio validation. |
| EchoGuard | `core/echo.py` | same | — | **Keep.** |
| Wake word | openWakeWord lazy, hey_jarvis fallback | — | — | **Keep + fix**: pin dep in requirements; document fallback honestly. |
| Languages contract | web: Hinglish/Urdu only; desktop ~30 | Hinglish/Urdu focus | **violates**: Hindi/English allowed | **Keep Mark web contract**; desktop auto-detect documented as separate scope. Reject new repo's widening. |
| Memory | JSON personal + TF-IDF facade SQLite | older/smaller | SQLite service + hindsight adapter | **Keep Mark** (one store). No new vector DB. Fix "vector/9-layer" wording to TF-IDF truth. |
| Agents ORIN…LOOP | control-plane labels → 5 profiles | same | workforce/factory screens | **Keep Mark**; finish LUMA/LOOP profiles or remove labels. |
| TaskEngine/scheduler/routines | working, checkpointed | older | tasks/schedules CRUD in TS | **Keep Mark** single scheduler. |
| Tools/actions | 20 TOOL actions | same set older | MCP client only | **Keep Mark.** |
| Security/permissions | broker+confirm+DPAPI (strong) | older | owner vault + ApprovalModal | **Keep Mark.** Concepts from new (approval modal UX) may be re-implemented. |
| MCP gateway | FastMCP `core/mcp/` | absent in old mainline path | `tools/mcp_client` | **Keep Mark.** |
| Skills system | `skills/` JSON manifests | `.agents/skills` 18 | 26 declarative skills + spec.json | **Keep Mark** runtime skills; import new skill *docs* only after license decision. |
| Capability factory/self-engineering | `core/self_engineering.py` 3-mode gate | — | app_factory proposals (`executionAllowed=false`) | **Keep Mark**; new factory = proposals-only, never auto-install. |
| Phone companion | PIN/QR pairing, AES-GCM (Mark) | — | — | **Keep Mark.** |
| 92-phase roadmap | referenced ("92 routes" ≠ phases) | — | **`phases92.ts` (original)** | **Recovered** → `docs/AYAT_92_CAPABILITY_ROADMAP.md`. |
| Tests/CI | 49 scripts, push-gate; no pytest | 22 scripts incl. barge-in bench | GH Action: tsc+17 TS+55 py unittest | **Keep Mark** runner style (unittest/scripts); port barge-in bench generator; consider pytest adapters only with proof. |
| Packaging | PyInstaller EXE (dashboard-only) | — | PySide6 packaging | **Keep Mark**; EXE smoke test required. |

## Junk to drop from old AYAT (do not port)

- `memory/tasks/t12*.json` runtime dumps, `skills/.history/test_cap/*`
- 4 of 5 `barge_in_benchmark_*.json` (keep latest in `reports/`)
- Stale `dashboard/static/os/assets/index-*.js` (Mark has newer chunks)
- Old `main.py` inline duplicate Silero (consolidate into one VAD module)

## License gate

Mark-LVIII: CC BY-NC 4.0 (`LICENSE`). AYAT-by-Google: no LICENSE file.
Old AYAT: LICENSE present (same Mark lineage). **No cross-repo code copying
until rights holders confirm terms.** All "Port/Re-implement" rows above are
clean-room rewrites informed by audited behavior, not file copies — except
old→Mark within the same CC BY-NC lineage, which still requires NC terms to
hold for the destination repo.
