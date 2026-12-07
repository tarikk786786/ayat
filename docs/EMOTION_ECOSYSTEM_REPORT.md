# AYAT Human Emotion Ecosystem Report

## Evaluated Reference Repositories
| Repository | Role / Evaluation | Decision |
|---|---|---|
| `vexyl-ai/vexyl-tts` | Self-hosted Indian TTS (`Divya` hi-IN, `Zainab` ur-IN) | **Integrated** (`providers/tts_vexyl.py`) |
| `google-ai-edge/mediapipe` | Optional local face/hand/pose landmarks | **Optional** (installable per `requirements.txt` note) |
| `pixiv/three-vrm` | VRM 3D rigged avatar standard for Three.js/R3F | **Compatible target** for future `.vrm` model drop-in in `dashboard/web/` |
| `google-research/goemotions` | 27-emotion taxonomy reference | **Pattern adapted** in `core/emotion_engine.py` |
| `ddlBoJack/emotion2vec`, `ihp-lab/LibreFace` | Heavyweight speech/facial neural models | **Deferred** (CPU-only 15.69 GB host; kept lightweight energy/context analysis) |

## Implemented Architecture
- `core/emotion_engine.py`: Multi-emotion detection, extensible `config/emotions.json`, Islamic emotional expressions (`sukoon`, `shukr`, `sabr`, `haya`, `rahmah`), and `build_response_plan()`.
- `gui/pages.py` (`AvatarStudioPage`): Live Emotion Studio with 12 one-click expression previews, intensity, voice style, and gesture output.
- `core/avatar.py`: Smooth shaded 3D companion surface without harsh wireframe clutter.
