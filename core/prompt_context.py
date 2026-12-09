"""core/prompt_context.py — Phase E shared prompt/context builder.

Desktop Live and web conversation both need the same personal-memory core and
specialist routing notes without duplicating formatting rules.
"""
from __future__ import annotations

from typing import Any


def build_memory_block(query: str = "", limit: int = 6) -> str:
    """Compact scored memory block for system/context prompts."""
    try:
        from core.memory_facade import retrieve

        hits = retrieve(query, domains=["personal", "project"], limit=limit)
    except Exception as exc:
        return f"[MEMORY UNAVAILABLE: {type(exc).__name__}]"
    if not hits:
        return ""
    lines = ["[SHARED MEMORY CONTEXT — use naturally, do not recite as a list]"]
    for hit in hits:
        lines.append(f"- ({hit['domain']}, conf={hit['confidence']}) {hit['text'][:220]}")
    return "\n".join(lines)


def build_legacy_prompt_memory() -> str:
    """Desktop Live core memory — keeps existing PROMPT_CORE_CHARS behaviour."""
    try:
        from memory.memory_manager import format_memory_for_prompt, load_memory

        return (format_memory_for_prompt(load_memory()) or "").strip()
    except Exception:
        return ""


def build_specialist_routing_note(agent_id: str = "ORIN") -> str:
    from core.orin_control_plane import task_engine_profile_for

    profile, note = task_engine_profile_for(agent_id)
    return f"[SPECIALIST ROUTING] agent={agent_id} → TaskEngine '{profile}' — {note}"


def build_shared_context(
    *,
    user_text: str = "",
    agent_id: str = "ORIN",
    include_memory: bool = True,
    include_routing: bool = True,
    include_legacy_prompt_memory: bool = False,
) -> dict[str, Any]:
    """One payload both desktop and web can attach to a turn.

    Live keeps ``include_legacy_prompt_memory=True`` so the existing
    ``format_memory_for_prompt`` core stays intact; web turns use the façade
    retrieve block keyed to the current user text.
    """
    parts: list[str] = []
    sources = {
        "memory_facade": False,
        "legacy_prompt_memory": False,
        "orin_profile_map": include_routing,
    }
    if include_routing:
        parts.append(build_specialist_routing_note(agent_id))
    if include_legacy_prompt_memory:
        legacy = build_legacy_prompt_memory()
        if legacy:
            parts.append(legacy)
            sources["legacy_prompt_memory"] = True
    if include_memory:
        block = build_memory_block(user_text, limit=6)
        if block:
            parts.append(block)
            sources["memory_facade"] = True
    text = "\n\n".join(parts)
    return {
        "ok": True,
        "agent_id": agent_id,
        "context": text,
        "chars": len(text),
        "sources": sources,
    }
