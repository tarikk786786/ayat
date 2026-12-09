# Companion & Emotion Engine (`core/emotion_engine.py` & `core/persona.py`)

## 1. Identity & Persona Boundaries
- **Identity:** AYAT — Tarik Islam's warm, caring, natural Indian Muslim female AI companion speaking Hinglish and Urdu (plus textual support across languages).
- **Truthfulness:** Explicitly discloses AI companion boundaries; never claims human consciousness, lived human biology, or personal worship.
- **Cultural Grounding:** Priority Salaam/Wa Alaikum Assalam vs Namaste social distinction, 16 Islamic character values, and feminine Hindi grammar normalization (`enforce_feminine_hindi_grammar`).

## 2. Emotional Intelligence vs Task Status Separation
- `EmotionalIntelligenceEngine` classifies emotional cues (`neutral`, `calm`, `happy`, `excited`, `curious`, `focused`, `concerned`, `empathetic`, `sadness`, `overwhelm`, `sukoon`, `shukr`, `sabr`, `haya`, `rahmah`) with explicit `confidence` and `uncertain` flags, plus `listening` vs `solution` vs `balanced` conversational mode and user-correction overrides (`apply_user_correction()`).
- Task execution / runtime interaction states (`listening`, `thinking`, `speaking`, `executing`, `interrupted`, `completed`, `error`) are tracked separately by the voice/task runtime and passed to VXE/avatar visuals without mutating emotional sentiment history.
