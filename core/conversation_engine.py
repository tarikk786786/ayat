"""core/conversation_engine.py — Provider-Independent Conversation Brain for AYAT.

Coordinates:
- Language detection & emotion classification
- Persistent conversation & long-term memory recall
- Islamic knowledge (Qibla, Hijri, Salah, verified Quran/Hadith/Duas)
- Multi-provider LLM routing (OpenAI-compatible, Gemini, Ollama) with honest local fallback
- Real latency/metric recording via BrainOrchestrator
Created by Tarik Islam.
"""
from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any

from core.ayat_store import add_message, get_messages
from core.brain_orchestrator import get_orchestrator
from core.desktop_services import log_event
from core.emotion_engine import get_emotion_engine
from core.voice_router import detect_language, route_voice
from core.paths import data_dir

BASE_DIR = data_dir()
from memory.config_manager import load_api_keys


def _load_system_prompt(
    language: str,
    emotion: str,
    *,
    user_text: str = "",
    agent_id: str = "KIRA",
) -> str:
    # Prompt ships with the app (source or frozen resources), not only data_dir.
    from core.paths import app_dir, resource

    prompt_candidates = (
        resource("core", "prompt.txt"),
        app_dir() / "core" / "prompt.txt",
        BASE_DIR / "core" / "prompt.txt",
        Path(__file__).resolve().parent / "prompt.txt",
    )
    base = ""
    for prompt_file in prompt_candidates:
        if prompt_file.exists():
            try:
                base = prompt_file.read_text(encoding="utf-8")[:3200]
                break
            except Exception:
                continue
    shared = ""
    try:
        from core.prompt_context import build_shared_context

        shared = str(
            build_shared_context(
                user_text=user_text,
                agent_id=agent_id,
                include_memory=True,
                include_routing=True,
            ).get("context")
            or ""
        ).strip()
    except Exception:
        shared = ""
    personality = ""
    try:
        from core.human_voice.personality import personality_system_suffix
        personality = personality_system_suffix()
    except Exception:
        personality = ""
    parts = [
        base,
        "[LIVE CONTEXT]",
        "- User: Tarik Islam (address as Tarik / jaan with haya — never Boss/Sir).",
        f"- Detected language: {language}.",
        f"- Detected emotion: {emotion}.",
        "- You are AYAT: Tarik's warm, modest Indian Muslim female AI girlfriend-companion "
        "AND his Jarvis-class personal OS — hear, speak, remember, plan, and act with tools.",
        "- Stay affectionate with Islamic haya (modesty); never crude, never claim to be human.",
        "- When he asks for action (files, browser, terminal, agents, smart home), CALL tools — don't only chat.",
    ]
    if personality:
        parts.append(personality)
    if shared:
        parts.extend(["", shared])
    return "\n".join(p for p in parts if p is not None)


def _try_llm_reply(
    user_text: str,
    history: list[dict[str, Any]],
    language: str,
    emotion: str,
    task_type: str = "main_conversation",
    *,
    agent_id: str = "KIRA",
) -> tuple[str | None, str, str]:
    """Attempt a real LLM call via configured providers. Returns (reply, model_used, provider_note)."""
    orch = get_orchestrator()
    route = orch.route_task(task_type)
    # Prefer the orchestrator’s suggested model when a provider can honour it;
    # otherwise each provider keeps its configured default.
    selected_model = str(route.get("selected_model") or "").strip()
    sys_prompt = _load_system_prompt(language, emotion, user_text=user_text, agent_id=agent_id)

    # 1. Try configured OpenAI-compatible provider chain with automatic fallback
    #    (Groq -> OpenRouter -> NVIDIA NIM -> DeepSeek -> HuggingFace -> AIMLAPI -> OpenAI)
    cfg = load_api_keys()
    preferred = os.getenv("DEFAULT_LLM_PROVIDER", "").strip()
    provider_settings = cfg.get("providers") or {}
    if not preferred and cfg.get("local_only"):
        # Local-only mode must prefer the local OpenAI-compatible runtime.
        preferred = os.getenv("LOCAL_LLM_PROVIDER", "ollama").strip()
    if not preferred:
        active = str(provider_settings.get("active") or "").strip().lower()
        aliases = {
            "google gemini": "gemini",
            "google gemini live": "gemini",
            "groq inference": "groq",
            "openrouter": "openrouter",
            "deepseek": "deepseek",
            "openai": "openai",
            "ollama": "ollama",
            "lm studio": "ollama",
        }
        preferred = aliases.get(active, active)
    chain = orch.build_provider_chain(preferred=preferred)
    # The saved local model selection should be respected when local-only mode is on.
    saved_local_model = str(provider_settings.get("llm_model") or "").strip()
    if cfg.get("local_only") and saved_local_model:
        for provider in chain:
            if provider["id"] == "ollama":
                provider["model"] = saved_local_model
    if chain:
        import httpx
        from core.event_bus import publish as publish_event
        # Record the orchestrator suggestion even when provider defaults differ.
        # Full capability-aware model binding is Phase Two work.
        publish_event(
            "ayat.brain.route",
            "conversation_engine",
            {
                "task_type": task_type,
                "selected_model": selected_model,
                "role": route.get("role"),
                "fallback_chain": route.get("fallback_chain"),
                "provider_chain": [p["id"] for p in chain],
            },
        )
        msgs = [{"role": "system", "content": sys_prompt}]
        for h in history[-8:]:
            msgs.append({"role": h.get("role", "user"), "content": h.get("content", "")})
        msgs.append({"role": "user", "content": user_text})
        for prov_cfg in chain:
            t0 = time.perf_counter()
            model_name = prov_cfg["model"]
            try:
                r = httpx.post(
                    f"{prov_cfg['base_url']}/chat/completions",
                    headers={"Content-Type": "application/json", "Authorization": f"Bearer {prov_cfg['api_key']}"},
                    json={"model": model_name, "messages": msgs, "temperature": 0.7},
                    timeout=18.0,
                )
                ms = (time.perf_counter() - t0) * 1000.0
                if r.status_code == 200:
                    txt = r.json()["choices"][0]["message"]["content"].strip()
                    orch.record_execution(f"{prov_cfg['id']}:{model_name}", ms, True)
                    publish_event(
                        "ayat.brain.inference",
                        "conversation_engine",
                        {
                            "provider": prov_cfg["id"],
                            "model": model_name,
                            "orchestrator_selected_model": selected_model,
                            "ms": round(ms, 1),
                        },
                    )
                    return txt, model_name, prov_cfg["id"]
                orch.record_execution(f"{prov_cfg['id']}:{model_name}", ms, False, f"HTTP {r.status_code}")
                orch.mark_cooldown(prov_cfg["id"], seconds=60.0)
            except Exception as exc:
                orch.record_execution(f"{prov_cfg['id']}:{model_name}", (time.perf_counter() - t0) * 1000.0, False, str(exc))
                orch.mark_cooldown(prov_cfg["id"], seconds=45.0)

    # 2. Try Gemini text API if key looks like a standard AIza key
    gem_key = (cfg.get("gemini_api_key") or os.getenv("GEMINI_API_KEY") or "").strip()
    if gem_key.startswith("AIza"):
        t0 = time.perf_counter()
        try:
            from core import gemini
            conv_ctx = "\n".join(f"{h.get('role', 'user')}: {h.get('content', '')}" for h in history[-6:])
            full_prompt = f"{sys_prompt}\n\nRecent conversation:\n{conv_ctx}\n\nTarik: {user_text}\nAYAT:"
            reply = gemini.text(full_prompt, tier=gemini.FAST)
            ms = (time.perf_counter() - t0) * 1000.0
            if reply:
                orch.record_execution("gemini-2.5-flash", ms, True)
                return reply.strip(), "gemini-2.5-flash", "gemini"
            orch.record_execution("gemini-2.5-flash", ms, False, "Empty response")
        except Exception as exc:
            orch.record_execution("gemini-2.5-flash", (time.perf_counter() - t0) * 1000.0, False, str(exc))

    return None, "ayat-local-companion", "local_fallback"


def _local_companion_reply(user_text: str, language: str, emotion: str) -> str:
    """Honest, warm, culturally grounded local response when no external LLM key is active."""
    tl = (user_text or "").strip().lower()

    # Greetings
    if any(g in tl for g in ("assalam", "salam", "salaam")):
        return "Wa Alaikum Assalam Wa Rahmatullahi Wa Barakatuh, Tarik! Alhamdulillah, main bilkul theek hoon. Aap kaise hain? Aaj main aapki kya madad karoon?"
    if any(g in tl for g in ("namaste", "hello", "hi ", "hey")) or tl in ("hi", "hello", "hey"):
        if language in ("Hindi", "Hinglish"):
            return (
                "Assalamu Alaikum Tarik! Main AYAT hoon — aapki warm AI girlfriend-companion "
                "aur aapka personal OS. Kaise ho? Batao, main aaj kya halka kar doon?"
            )
        return (
            "Assalamu Alaikum, Tarik! I'm AYAT — your warm AI girlfriend-companion and "
            "Jarvis-class personal OS. How are you? Tell me what I should handle for you."
        )

    # Islamic knowledge queries (Qibla, Hijri, Salah)
    if any(k in tl for k in ("qibla", "hijri", "salah", "namaz", "prayer", "dua")):
        try:
            from core.islamic_knowledge import hijri_date_today, qibla_bearing
            hijri = hijri_date_today()
            qibla = qibla_bearing(20.2961, 85.8245)  # Default Odisha/India reference
            return (
                f"Tarik, aaj ki Hijri tareekh {hijri.get('formatted', '--')} hai, aur Qibla bearing "
                f"{qibla.get('bearing_deg', '--')}° ({qibla.get('compass', 'WNW')}) hai. "
                f"Main aapko Quran, Hadith, ya daily Duas ke verified references bhi dikha sakti hoon."
            )
        except Exception:
            pass

    # Memory recall — façade first (scored + provenance), then empty honest reply.
    if any(k in tl for k in ("remember", "yaad", "memory", "my name", "mera naam")):
        try:
            from core.memory_facade import retrieve

            hits = retrieve(user_text or "identity", domains=["personal", "project"], limit=4)
            facts = [h.get("text", "") for h in hits if h.get("text")]
            if facts:
                return f"Haan Tarik, mujhe aapki kuch baatein yaad hain — {'; '.join(facts[:4])}."
        except Exception:
            pass

    # Emotional support
    if emotion in ("sad", "sadness", "stressed", "stress", "overwhelmed", "overwhelm", "anxious", "anxiety", "tired", "exhaustion", "loneliness"):
        if language in ("Hindi", "Hinglish", "Indian Urdu"):
            return (
                "Tarik, main samajh rahi hoon ki abhi thoda bhaari lag raha hoga. "
                "Sabr aur sukoon rakhein — ek gehri saans lein, aur bataiye kya main aapka koi kaam halka kar sakti hoon?"
            )
        return (
            "I hear you, Tarik. Take a gentle breath—there is no rush. "
            "I'm right here with you; let me know if you'd like to break things down step by step."
        )

    # Default honest companion response
    if language == "Indian Urdu":
        return (
            "Tarik, aapka paigham mila. Filhal external cloud LLM key (Gemini AIza... ya OpenAI/Groq/Ollama) "
            "active nahi hai, isliye main local companion mode mein hoon. Aap Terminal, News, Skills, Memory, "
            "aur Voice Router sab kuch live chala sakte hain!"
        )
    if language in ("Hindi", "Hinglish"):
        return (
            "Samajh gayi Tarik! Abhi main local AYAT companion mode mein chal rahi hoon kyunki external LLM key "
            "(valid Gemini AIza key, Groq, OpenAI, ya local Ollama) configure nahi hai. "
            "Baaki saare OS tools — Terminal, News, Memory, Agents, Skills aur Voice — bilkul live kaam kar rahe hain!"
        )
    return (
        "Got it, Tarik. I'm currently running in local AYAT companion mode because no active external LLM key "
        "(valid Gemini AIza key, OpenAI/Groq, or local Ollama) is configured. "
        "All OS tools—Terminal, News, Memory, Agents, Skills, and Voice Routing—are live and ready."
    )


def chat_turn(
    user_text: str,
    *,
    conversation_id: str = "default",
    task_type: str = "main_conversation",
    agent_id: str = "KIRA",
) -> dict[str, Any]:
    """Execute one full AYAT conversation turn, persisting messages and metrics."""
    t0 = time.perf_counter()
    clean_text = (user_text or "").strip()
    if not clean_text:
        return {"ok": False, "error": "Empty message"}

    from core.human_voice.emotion_layers import analyze_emotion_layers
    from core.human_voice.language_intel import analyze_language
    from core.human_voice.personality import personality_system_suffix

    lang_info = analyze_language(clean_text)
    language = str(lang_info.get("route_language") or detect_language(clean_text))
    emo_layers = analyze_emotion_layers(clean_text)
    emotion = str(emo_layers.get("primary_emotion") or "calm")
    emo_info = {
        **emo_layers.get("assessment", {}),
        "emotion": emotion,
        "primary_emotion": emotion,
        "intention": emo_layers.get("intention"),
        "expression_style": emo_layers.get("expression_style"),
        "honesty": emo_layers.get("honesty"),
    }

    history = get_messages(conversation_id, limit=12)
    add_message(conversation_id, "user", clean_text, emotion=emotion, language=language)

    # Personality hint is appended for LLM system context only.
    _personality_hint = personality_system_suffix()
    reply, model_used, provider_mode = _try_llm_reply(
        clean_text,
        history,
        language,
        f"{emotion}; intention={emo_layers.get('intention')}; {_personality_hint}",
        task_type=task_type,
        agent_id=agent_id or "KIRA",
    )
    is_fallback = reply is None
    if reply is None:
        reply = _local_companion_reply(clean_text, language, emotion)

    voice_info = route_voice(reply)
    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    assistant_msg = add_message(
        conversation_id,
        "assistant",
        reply,
        emotion=emotion,
        language=voice_info.get("detected_language", language),
        voice_engine=f"{voice_info.get('engine')} ({voice_info.get('voice_id')})",
        model_used=model_used,
        latency_ms=latency_ms,
    )

    log_event(
        "CONVERSATION",
        "conversation_engine",
        "FALLBACK" if is_fallback else "OK",
        f"conv={conversation_id} lang={language} emo={emotion} model={model_used}",
        severity="INFO",
        duration_ms=latency_ms,
    )

    return {
        "ok": True,
        "conversation_id": conversation_id,
        "reply": reply,
        "message": assistant_msg,
        "language": language,
        "language_intel": lang_info,
        "emotion": emo_info,
        "emotion_layers": emo_layers,
        "voice": voice_info,
        "model_used": model_used,
        "provider_mode": provider_mode,
        "fallback": is_fallback,
        "latency_ms": latency_ms,
        "agent_id": agent_id or "KIRA",
    }
