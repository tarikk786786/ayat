"""core/prompt_context.py — Phase E shared prompt/context builder.

Desktop Live and web conversation both need the same personal-memory core and
specialist routing notes without duplicating formatting rules.
"""
from __future__ import annotations

from typing import Any


def build_memory_block(query: str = "", limit: int = 6) -> str:
    """Compact memory block for system/context prompts."""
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
) -> dict[str, Any]:
    """One payload both desktop and web can attach to a turn."""
    parts: list[str] = []
    if include_routing:
        parts.append(build_specialist_routing_note(agent_id))
    if include_memory:
        block = build_memory_block(user_text, limit=6)
        if block:
            parts.append(block)
    text = "\n\n".join(parts)
    return {
        "ok": True,
        "agent_id": agent_id,
        "context": text,
        "chars": len(text),
        "sources": {
            "memory_facade": include_memory,
            "orin_profile_map": include_routing,
        },
    }
