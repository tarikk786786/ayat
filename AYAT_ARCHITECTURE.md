# AYAT (AYYAT) — Personal AI Companion

**Created by:** Tarik Islam  
**Tagline:** *Your world, understood.*  
**Upstream Base:** Built on the open-source architecture of [FatihMakes/Mark-LVIII](https://github.com/FatihMakes/Mark-LVIII), preserving all upstream copyright, licence files (`LICENSE`), and third-party dependency notices.

## Architecture Overview
- **Desktop Spatial OS (`gui/`)**: PyQt6 interface with Deep Emerald (`#103B36`), Champagne Gold (`#C5A46D`), Warm Ivory (`#F7F2E7`), and Charcoal (`#171A1E`) theme (`gui/theme.py`), 3D Reactor (`gui/reactor.py`), 3D Human Avatar (`core/avatar.py`), and 15 subsystem pages (`gui/pages.py`).
- **8-Brain Cognitive Orchestrator (`core/brain_orchestrator.py`)**: Maps Conversation, Reasoning, Coding, Research, Vision, Memory, Fast, and Review roles to `core/gemini.py` and `providers/` (`Ollama`, `LM Studio`, `llama.cpp`, `vLLM`, OpenAI-compatible APIs).
- **Emotional Intelligence (`core/emotion_engine.py`)**: Context-aware classification across positive, difficult, social, and complex emotions with confidence/uncertainty, listening-vs-solution detection, and user correction.
- **Islamic Knowledge & Values (`core/islamic_knowledge.py`)**: 16 Islamic values (Rahmah, Sabr, Shukr, Tawakkul, Haya, Ihsan, Adab, Husn al-Dhann, Afw, Rifq, Sidq, Amanah, Raja, Khawf, Khushu, Ridha), verified Quran/Hadith/Seerah/Tafsir/Duas/Adhkar with source & authenticity grades, Qibla bearing, Hijri date, and Salah time estimation.
- **Language-Aware Voice Router (`core/voice_router.py`)**: Routes Hinglish/Hindi to Sarvam Bulbul V4 Flash (`simran_enhi_companion` / `ishita_enhi_companion`), Indian Urdu to Azure Neural TTS (`ur-IN-GulNeural`), Hindi alternative (`hi-IN-SwaraNeural`), and offline fallbacks (`IndicF5` for Hindi/Bengali/Odia only — not Urdu — and `Piper` Urdu female / `Gemini Live Aoede`).
- **Skills, Plugins & Actions (`skills/`, `core/skill_registry.py`, `plugins/`, `actions/`)**: Structured skill manifests + dynamic action/plugin discovery.

## Quick Start & Testing
```powershell
cd C:\Users\tarik\Desktop\BIRIYANI\Mark-LVIII
.\.venv\Scripts\python.exe tools\test_ayat_suite.py
.\.venv\Scripts\python.exe main.py
```

### Environment Variables (Optional Voice Engines)
- `SARVAM_API_KEY` — Enables Sarvam Bulbul V4 Flash (`simran_enhi_companion` / `ishita_enhi_companion`).
- `AZURE_SPEECH_KEY` & `AZURE_SPEECH_REGION` — Enables Azure Neural TTS (`ur-IN-GulNeural` / `hi-IN-SwaraNeural`).
- `config/api_keys.json` (git-ignored) — Stores Gemini API key, assistant name (`AYAT`), user name (`Tarik`), voice (`Aoede`), and UI theme (`#C5A46D`).
