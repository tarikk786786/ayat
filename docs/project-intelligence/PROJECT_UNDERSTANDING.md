# Project Understanding Report — AYAT (Mark-LVIII Base)

## 1. Executive Summary
- **Product:** AYAT — Personal AI Companion (*"Your world, understood. · Created by Tarik Islam"*)
- **Upstream Base:** `FatihMakes/Mark-LVIII` (upstream `LICENSE` and attribution preserved)
- **Runtime:** Python 3.12.13 (`.venv`), PyQt6 desktop OS (`main.py` + `ui.py` + `gui/`), FastAPI web/mobile dashboard (`dashboard/server.py`).

## 2. Feature Truth Table (Verified)
| Capability | Status | Evidence / Module |
|---|---|---|
| AYAT Emerald & Gold UI + 15 Pages | Verified Working | `gui/theme.py`, `gui/pages.py`, `gui/window.py` (`tools/test_ayat_suite.py`) |
| 3D Companion (`face`) & 3D Reactor (`core`) | Verified Working | `core/avatar.py`, `gui/reactor.py`, `gui/hud.py` |
| 8-Brain & 10-Task Orchestrator | Verified Working | `core/brain_orchestrator.py` (`tools/test_brain_and_factory.py`) |
| ORIN 7-Agent Control Plane & SQLite Store | Verified Working | `core/orin_control_plane.py`, `memory/ayat_os.db` |
| Emotional Intelligence Engine | Verified Working | `core/emotion_engine.py` |
| Islamic Knowledge & Values (16 values, Qibla, Hijri, Salah) | Verified Working | `core/islamic_knowledge.py` |
| Language-Aware Voice Router (VEXYL / Sarvam / Azure / Aoede) | Verified Working | `core/voice_router.py`, `providers/tts_vexyl.py`, `providers/tts_sarvam.py`, `providers/tts_azure.py` |
| Multi-Source Capability Discovery & Factory | Verified Working | `core/capability_discovery.py`, `core/capability_factory.py` |
| Windows OS Shortcuts & AUMID | Verified Working | `Desktop\AYAT.lnk`, `Start Menu\Programs\AYAT.lnk`, `config/ayat.ico` |
| Live VEXYL-TTS (`indic-parler-tts`) Audio | Needs Server/Weights | Requires ~6 GB model weights & running `vexyl_tts_server.py` |
| Live Gemini Live Audio | Needs `AIza...` Key | Current `AQ.Ab8RN6...` key returns HTTP 403 on Live WebSocket |
