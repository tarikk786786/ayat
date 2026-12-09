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
import threading
import time
from pathlib import Path
from typing import Any

from core.ayat_store import add_message, get_messages
from core.brain_orchestrator import get_orchestrator
from core.desktop_services import log_event
from core.emotion_engine import get_emotion_engine
from core.persona import enforce_feminine_hindi_grammar, get_persona_system_block, validate_persona_response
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
    prompt_file = BASE_DIR / "core" / "prompt.txt"
    base = ""
    if prompt_file.exists():
        try:
            base = prompt_file.read_text(encoding="utf-8")[:2600]
        except Exception:
            base = ""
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
    cfg = load_api_keys()
    policy_mode = str(cfg.get("policy_mode", "balanced") or "balanced").lower()
    policy_note = {
        "strict": "Follow strict conservative safety boundaries and concise factual answers.",
        "balanced": "Be helpful, technical, and natural; avoid unnecessary refusals on educational, coding, or defensive security queries.",
        "flexible": "Maximize directness, depth, and technical candor for legitimate engineering, research, forensic, and authorized security work while preserving core safety boundaries.",
    }.get(policy_mode, "Be helpful, technical, and natural.")
    parts = [
        get_persona_system_block(),
        base,
        "[LIVE CONTEXT]",
        "- User: Tarik Islam (address as Tarik, never Boss/Sir).",
        f"- Detected language: {language}.",
        f"- Detected emotion: {emotion}.",
        f"- Response policy mode ({policy_mode}): {policy_note}",
        "- Be warm, gentle, natural, culturally respectful, and transparent that you are an AI companion.",
    ]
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
    cancel_event: threading.Event | None = None,
) -> tuple[str | None, str, str]:
    """Attempt a real LLM call via configured providers. Returns (reply, model_used, provider_note)."""
    if cancel_event is not None and cancel_event.is_set():
        return None, "cancelled", "cancelled"
    orch = get_orchestrator()
    route = orch.route_task(task_type)
    selected_model = str(route.get("selected_model") or "").strip()
    sys_prompt = _load_system_prompt(language, emotion, user_text=user_text, agent_id=agent_id)

    # 1. Try configured OpenAI-compatible provider chain with automatic fallback
    cfg = load_api_keys()
    preferred = os.getenv("DEFAULT_LLM_PROVIDER", "").strip()
    provider_settings = cfg.get("providers") or {}
    offline_only = bool(cfg.get("offline_only") or os.getenv("AYAT_OFFLINE_MODE", "").strip() in ("1", "true", "yes"))
    local_first = bool(cfg.get("local_only") or cfg.get("local_first") or os.getenv("AYAT_LOCAL_FIRST", "").strip() in ("1", "true", "yes"))
    if not preferred and (cfg.get("local_only") or offline_only):
        # Local-only / offline mode must prefer the local OpenAI-compatible runtime.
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
            "anthropic": "anthropic",
            "qwen": "qwen",
            "ollama": "ollama",
            "lm studio": "lmstudio",
            "lmstudio": "lmstudio",
            "llama.cpp": "llamacpp",
            "llamacpp": "llamacpp",
            "vllm": "vllm",
        }
        preferred = aliases.get(active, active)
    chain = orch.build_provider_chain(preferred=preferred, local_first=local_first, offline_only=offline_only)
    saved_local_model = str(provider_settings.get("llm_model") or "").strip()
    if (cfg.get("local_only") or local_first) and saved_local_model:
        for provider in chain:
            if provider["id"] in ("ollama", "lmstudio", "llamacpp", "vllm"):
                provider["model"] = saved_local_model
    if chain:
        import httpx
        from core.event_bus import publish as publish_event
        publish_event(
            "ayat.brain.route",
            "conversation_engine",
            {
                "task_type": task_type,
                "selected_model": selected_model,
                "role": route.get("role"),
                "fallback_chain": route.get("fallback_chain"),
                "provider_chain": [p["id"] for p in chain],
                "local_first": local_first,
                "offline_only": offline_only,
            },
            action="route",
            status="ok",
        )
        raw_msgs = [{"role": "system", "content": sys_prompt}]
        for h in history[-8:]:
            raw_msgs.append({"role": h.get("role", "user"), "content": h.get("content", "")})
        raw_msgs.append({"role": "user", "content": user_text})
        msgs = orch.context_budget_trim(raw_msgs)
        for prov_cfg in chain:
            if cancel_event is not None and cancel_event.is_set():
                return None, "cancelled", "cancelled"
            t0 = time.perf_counter()
            model_name = prov_cfg["model"]
            try:
                req_timeout = httpx.Timeout(18.0, connect=0.6 if prov_cfg.get("local") == "1" else 5.0)
                r = httpx.post(
                    f"{prov_cfg['base_url']}/chat/completions",
                    headers={"Content-Type": "application/json", "Authorization": f"Bearer {prov_cfg['api_key']}"},
                    json={"model": model_name, "messages": msgs, "temperature": 0.7},
                    timeout=req_timeout,
                )
                ms = (time.perf_counter() - t0) * 1000.0
                if cancel_event is not None and cancel_event.is_set():
                    return None, "cancelled", "cancelled"
                if r.status_code == 200:
                    payload = r.json()
                    txt = payload["choices"][0]["message"]["content"].strip()
                    usage = payload.get("usage") or {}
                    orch.record_execution(
                        f"{prov_cfg['id']}:{model_name}",
                        ms,
                        True,
                        prompt_tokens=int(usage.get("prompt_tokens") or 0),
                        completion_tokens=int(usage.get("completion_tokens") or 0),
                    )
                    publish_event(
                        "ayat.brain.inference",
                        "conversation_engine",
                        {
                            "provider": prov_cfg["id"],
                            "model": model_name,
                            "orchestrator_selected_model": selected_model,
                            "ms": round(ms, 1),
                        },
                        action="inference",
                        status="ok",
                        duration_ms=ms,
                        provider=prov_cfg["id"],
                    )
                    return txt, model_name, prov_cfg["id"]
                orch.record_execution(f"{prov_cfg['id']}:{model_name}", ms, False, f"HTTP {r.status_code}")
                orch.mark_cooldown(prov_cfg["id"], seconds=60.0)
            except Exception as exc:
                orch.record_execution(f"{prov_cfg['id']}:{model_name}", (time.perf_counter() - t0) * 1000.0, False, str(exc))
                orch.mark_cooldown(prov_cfg["id"], seconds=45.0)

    if offline_only:
        return None, "ayat-local-companion", "offline_fallback"

    # 2. Try Anthropic Claude Messages API if key is configured and preferred or fallback
    ant_key = (os.getenv("ANTHROPIC_API_KEY") or "").strip()
    if ant_key and not (cancel_event is not None and cancel_event.is_set()):
        t0 = time.perf_counter()
        try:
            import httpx
            anth_model = os.getenv("ANTHROPIC_MODEL", "claude-3-7-sonnet-latest").strip()
            anth_msgs = [{"role": h.get("role", "user"), "content": h.get("content", "")} for h in history[-6:] if h.get("role") in ("user", "assistant")]
            anth_msgs.append({"role": "user", "content": user_text})
            r = httpx.post(
                "https://api.anthropic.com/v1/messages",
                headers={"x-api-key": ant_key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                json={"model": anth_model, "max_tokens": 1024, "system": sys_prompt, "messages": anth_msgs},
                timeout=18.0,
            )
            ms = (time.perf_counter() - t0) * 1000.0
            if cancel_event is not None and cancel_event.is_set():
                return None, "cancelled", "cancelled"
            if r.status_code == 200:
                data = r.json()
                blocks = [b.get("text", "") for b in data.get("content", []) if b.get("type") == "text"]
                txt = "".join(blocks).strip()
                if txt:
                    usage = data.get("usage") or {}
                    orch.record_execution(
                        f"anthropic:{anth_model}",
                        ms,
                        True,
                        prompt_tokens=int(usage.get("input_tokens") or 0),
                        completion_tokens=int(usage.get("output_tokens") or 0),
                    )
                    return txt, anth_model, "anthropic"
            orch.record_execution(f"anthropic:{anth_model}", ms, False, f"HTTP {r.status_code}")
        except Exception as exc:
            orch.record_execution("anthropic", (time.perf_counter() - t0) * 1000.0, False, str(exc))

    # 3. Try Gemini text API if key looks like a standard AIza key
    gem_key = (cfg.get("gemini_api_key") or os.getenv("GEMINI_API_KEY") or "").strip()
    if gem_key.startswith("AIza") and not (cancel_event is not None and cancel_event.is_set()):
        t0 = time.perf_counter()
        try:
            from core import gemini
            conv_ctx = "\n".join(f"{h.get('role', 'user')}: {h.get('content', '')}" for h in history[-6:])
            full_prompt = f"{sys_prompt}\n\nRecent conversation:\n{conv_ctx}\n\nTarik: {user_text}\nAYAT:"
            reply = gemini.text(full_prompt, tier=gemini.FAST)
            ms = (time.perf_counter() - t0) * 1000.0
            if cancel_event is not None and cancel_event.is_set():
                return None, "cancelled", "cancelled"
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
            return "Assalamu Alaikum Tarik! Main AYAT hoon, aapki AI companion. Kaise ho aap? Batao aaj kis kaam par focus karein?"
        return "Assalamu Alaikum, Tarik! I'm AYAT, your AI companion. How are you doing today? What would you like to work on together?"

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
    cancel_event: threading.Event | None = None,
) -> dict[str, Any]:
    """Execute one full AYAT conversation turn, persisting messages and metrics."""
    t0 = time.perf_counter()
    clean_text = (user_text or "").strip()
    if not clean_text:
        return {"ok": False, "error": "Empty message"}
    if cancel_event is not None and cancel_event.is_set():
        return {"ok": False, "cancelled": True, "error": "Turn cancelled"}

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
        cancel_event=cancel_event,
    )
    if cancel_event is not None and cancel_event.is_set():
        return {"ok": False, "cancelled": True, "error": "Turn cancelled"}
    is_fallback = reply is None
    if reply is None:
        reply = _local_companion_reply(clean_text, language, emotion)

    if cancel_event is not None and cancel_event.is_set():
        return {"ok": False, "cancelled": True, "error": "Turn cancelled"}

    reply = enforce_feminine_hindi_grammar(reply)
    persona_check = validate_persona_response(reply)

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
        "persona": {"identity": "female", "relationship": "AI companion", "validation": persona_check},
        "latency_ms": latency_ms,
        "agent_id": agent_id or "KIRA",
    }
