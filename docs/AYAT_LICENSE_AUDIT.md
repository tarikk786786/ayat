# AYAT — License Audit (2026-12-14)

## Repo-level

| Repo | License found | Consequence |
|---|---|---|
| Mark-LVIII (destination) | **CC BY-NC 4.0** (`LICENSE`, © FatihMakes) | Code may be used/shared with attribution, non-commercial only; derivatives must keep NC. Commercial distribution needs separate permission. |
| Old AYAT `tarikk786786/ayat` | `LICENSE` present (Mark lineage) | Same NC terms assumed; old→Mark moves stay inside same lineage but NC still applies. |
| New AYAT-by-Google `tarikk786786/AYAT-by-google` | **No LICENSE file** | All rights reserved by default. **No code may be copied** into Mark-LVIII. Concepts/contracts re-implemented cleanly only (ADR-002). |
| `Desktop\AYAT-JARVIS` (non-source) | — | Not integrated (directive: no second backend). |

**Release blocker:** confirm with rights holders whether Mark-LVIII remains
CC BY-NC 4.0 or is relicensed (e.g. MIT/Apache-2.0 with FatihMakes consent),
and add an explicit LICENSE + origin notes for AYAT-by-google concepts.
Until then this branch contains only original code and documentation.

## Dependency spot-check (from `requirements.txt`, audit date)

| Package | License (upstream) | Note |
|---|---|---|
| PyQt6 | GPL v3 / commercial | Desktop app OK; EXE redistribution terms need review if ever sold (NC repo: moot until relicense). |
| faster-whisper / CTranslate2 | MIT | Model weights per selected Whisper size (MIT). |
| google-genai, httpx, requests, bs4 | Apache-2.0 / BSD | Fine. |
| playwright | Apache-2.0 | Browsers = Chromium (BSD). |
| opencv-python | Apache-2.0 (4.x main repo; binding notes) | Fine for NC use. |
| fastapi/uvicorn, fastmcp, mcp | MIT | Fine. |
| cryptography | BSD/Apache/MIT | Fine. |
| yt-dlp | Unlicense | Deliberately unbounded in requirements (YouTube churn) — keep current. |
| onnxruntime + silero-vad (proposed) | MIT runtime; Silero VAD MIT | Approved in ADR-005 (not yet added). |
| openWakeWord (proposed pin) | Apache-2.0 | Approved pin (not yet added). |

No paid service is required by the standing stack. Cloud providers
(Gemini/Sarvam/Azure/OpenAI/Groq) are free-tier, user-key, optional —
see AYAT_ARCHITECTURE_DECISIONS.md ADR-008. Kokoro/Piper voice *weights*
need per-voice license checks before any bundling (new repo flagged this).

## Secrets

`.env` (1,347 B) and `config/api_keys.json` exist locally, are untracked,
and are covered by `.gitignore`. Contents were not read or printed in this
audit. Push gate secret-path scan: PASS.
