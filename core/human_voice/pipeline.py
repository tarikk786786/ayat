"""Unified Human Voice Intelligence façade.

Wraps existing STT/TTS/conversation/emotion modules. Does not open a second
microphone owner or replace Gemini Live / MediaRecorder transports.
"""
from __future__ import annotations

from typing import Any

from core.human_voice.adapters import adapter_summary
from core.human_voice.benchmark import benchmark_plan
from core.human_voice.emotion_layers import analyze_emotion_layers
from core.human_voice.language_intel import analyze_language
from core.human_voice.memory import get_voice_preferences
from core.human_voice.observability import recent_voice_events, record_voice_event
from core.human_voice.personality import get_active_personality, list_personalities, personality_system_suffix
from core.human_voice.prosody import EXPRESSION_VOCABULARY, resolve_prosody


def system_status() -> dict[str, Any]:
    from core.human_voice.specialists import specialist_summary
    from core.voice_pipeline import voice_diagnostics
    from core.voice_router import get_local_voice_stack_status

    prefs = get_voice_preferences()
    personality = get_active_personality()
    return {
        "ok": True,
        "system": "AYAT Human Voice Intelligence",
        "phase": 1,
        "personality": personality.id,
        "preferences": prefs,
        "expression_vocabulary": list(EXPRESSION_VOCABULARY),
        "adapters": adapter_summary(),
        "specialists": specialist_summary(),
        "stack": get_local_voice_stack_status(),
        "diagnostics": voice_diagnostics(),
        "benchmark": benchmark_plan(),
        "recent_events": recent_voice_events(10),
        "honesty": [
            "Emotion labels are candidate cues, not facts about inner state.",
            "SenseVoiceSmall is not an Indian-language emotion engine.",
            "Diarization is not identity recognition.",
            "Pipecat/LiveKit/Bolo are deferred adapters — not co-primaries.",
            "Specialists (Silero/DeepFilterNet/openWakeWord/pyannote/WhisperLiveKit) are optional tools, not chat LLMs.",
        ],
    }


def process_text_turn(
    user_text: str,
    *,
    conversation_id: str = "default",
    task_type: str = "main_conversation",
    audio_rms: float = 0.0,
    preferred_voice: str = "",
    style: str = "",
    speed: float = 1.0,
) -> dict[str, Any]:
    """Full text→understand→reply→voice-control turn using existing conversation_engine."""
    from core.conversation_engine import chat_turn

    lang = analyze_language(user_text)
    emo = analyze_emotion_layers(user_text, audio_rms=audio_rms)
    pros = resolve_prosody(
        expression_style=str(emo.get("expression_style") or ""),
        voice_style=str(emo.get("voice_style") or style or ""),
        emotion=str(emo.get("primary_emotion") or ""),
        speed=speed,
    )
    record_voice_event(
        "turn_start",
        {
            "summary": f"lang={lang.get('language')} emo={emo.get('primary_emotion')}",
            "language": lang,
            "emotion": {"primary": emo.get("primary_emotion"), "intention": emo.get("intention")},
        },
    )

    # Inject personality + layered emotion into the chat path via emotion alias fix
    # already handled in conversation_engine; pass through chat_turn.
    result = chat_turn(user_text, conversation_id=conversation_id, task_type=task_type)
    if not result.get("ok"):
        return {**result, "language_intel": lang, "emotion_layers": emo, "prosody": pros}

    # Enrich with intelligence layers (do not overwrite successful reply).
    result["language_intel"] = lang
    result["emotion_layers"] = emo
    result["prosody"] = pros
    result["personality"] = get_active_personality().id
    result["personality_hint"] = personality_system_suffix()
    if preferred_voice:
        result["preferred_voice"] = preferred_voice
    record_voice_event(
        "turn_complete",
        {
            "summary": f"model={result.get('model_used')} fallback={result.get('fallback')}",
            "latency_ms": result.get("latency_ms"),
        },
    )
    return result


def prepare_speak(
    text: str,
    *,
    emotion: str = "",
    style: str = "warm",
    speed: float = 1.0,
    preferred_voice: str = "",
) -> dict[str, Any]:
    """Build synthesis control payload, then synthesize via voice_pipeline."""
    from core.voice_pipeline import synthesize_speech

    emo = analyze_emotion_layers(text) if not emotion else None
    expression = (emo or {}).get("expression_style", "") if emo else ""
    voice_style = style or ((emo or {}).get("voice_style") if emo else "warm")
    primary = emotion or ((emo or {}).get("primary_emotion") if emo else "calm")
    pros = resolve_prosody(expression_style=str(expression or ""), voice_style=str(voice_style or ""), emotion=str(primary), speed=speed)
    synth = synthesize_speech(
        text,
        preferred_voice=preferred_voice,
        style=str(voice_style or "warm"),
        emotion=str(primary or "calm"),
        speed=float(pros["controls"].get("pace") or speed or 1.0),
    )
    record_voice_event("tts", {"summary": f"engine={synth.get('engine')} ok={synth.get('ok')}"})
    return {"ok": bool(synth.get("ok")), "prosody": pros, "synthesis": synth, "emotion_layers": emo}


def list_capability_map() -> dict[str, Any]:
    return {
        "listening": [
            "microphone_input", "wake_word_optional", "vad_partial", "asr_whisper",
            "language_heuristic", "noise_browser_constraints",
        ],
        "supported_spoken_languages": ["Hinglish", "Urdu"],
        "understanding": [
            "intent_via_llm_or_local_companion", "hinglish_urdu_code_switching",
            "urdu_script_and_roman_urdu_cues", "emotion_text_layers", "conversation_memory_partial",
        ],
        "speaking": [
            "vexyl_sarvam_azure_sapi_ladder", "prosody_controls", "interrupt_partial",
            "female_voice_identity_goal",
        ],
        "deferred": [
            "diarization", "vocal_emotion_models", "sound_events", "bolo_pipecat_livekit",
            "full_duplex_web", "dedicated_odia_asr_tts",
        ],
        "personalities": list_personalities(),
    }
