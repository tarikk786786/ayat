# AYAT Humanoid Android Avatar Evaluation Report

## Evaluated Repositories
| Repository | Evaluation | Decision |
|---|---|---|
| `NVIDIA/Audio2Face-3D` | High-fidelity neural facial animation; requires NVIDIA RTX/CUDA GPU | **Deferred** (current host has no NVIDIA GPU; CPU-only) |
| `interviewflowai/talking-avatar` | Lightweight web-based audio-driven lip-sync | **Pattern adapted** for low-latency CPU/browser execution |
| `google-ai-edge/mediapipe` | Local face/hand landmark tracking | **Optional** (`requirements.txt` optional extra) |
| `olatunde85/3d-gen` & `abdulrehman043/humanforge` | Mesh generation references | **Studied** (custom Three.js humanoid android bust + PyQt6 `HoloAvatar` used directly with zero external paid assets) |

## Implemented Capabilities
- **Web 3D Android Avatar (`dashboard/web/src/components/AyatCore3D.tsx`)**: Toggleable `Core` / `Android Avatar` mode in Three.js / R3F with warm skin tone, modest emerald & gold hijab drape, restrained cybernetic temple accents, periodic eye blinking, head sway, and audio-reactive jaw articulation.
- **Desktop 3D Avatar (`core/avatar.py`)**: Smooth shaded 3D companion mesh with viseme lip-sync and 21+ emotion expressions.
- **2D Fallback**: Automatic & manual WebGL 2D fallback preserved for low-end or non-WebGL environments.
