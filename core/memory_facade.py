"""core/memory_facade.py — Phase E unified memory retrieve/write façade.

Wraps existing long-term JSON (`memory.memory_manager`) and chat messages
(`core.ayat_store`) behind one retrieval shape with domain, score, confidence,
and provenance. Does not install a vector DB.
"""
from __future__ import annotations

import re
import time
from typing import Any

DOMAINS = ("personal", "episodic", "project", "working")

_CATEGORY_TO_DOMAIN = {
    "identity": "personal",
    "preferences": "personal",
    "relationships": "personal",
    "wishes": "personal",
    "notes": "personal",
    "projects": "project",
}


def _score_text(query: str, *parts: str) -> float:
    words = [w for w in re.split(r"[^\w]+", (query or "").lower()) if len(w) > 1]
    if not words:
        return 0.35
    hay = " ".join(p.lower() for p in parts if p)
    score = 0.0
    for w in words:
        if w in hay:
            score += 1.0
        if any(p.lower() == w for p in parts if p):
            score += 1.5
    return score


def _personal_hits(query: str, limit: int) -> list[dict[str, Any]]:
    from memory.memory_manager import load_memory

    memory = load_memory()
    rows: list[dict[str, Any]] = []
    for cat, items in memory.items():
        if not isinstance(items, dict):
            continue
        domain = _CATEGORY_TO_DOMAIN.get(cat, "personal")
        for key, entry in items.items():
            if not isinstance(entry, dict):
                continue
            value = str(entry.get("value") or "").strip()
            if not value:
                continue
            score = _score_text(query, cat, key, value)
            if query and score <= 0:
                continue
            rows.append(
                {
                    "id": f"lt:{cat}/{key}",
                    "domain": domain,
                    "text": f"{cat}/{key}: {value}",
                    "score": float(score if query else 1.0),
                    "confidence": 0.85 if cat == "identity" else 0.7,
                    "source": "memory/long_term.json",
                    "ts": entry.get("updated") or "",
                    "meta": {"category": cat, "key": key},
                }
            )
    rows.sort(key=lambda r: (-r["score"], str(r.get("ts") or "")))
    return rows[: max(1, limit)]


def _episodic_hits(query: str, limit: int) -> list[dict[str, Any]]:
    try:
        from core.ayat_store import get_conn
    except Exception:
        return []

    conn = get_conn()
    try:
        # Recent messages across conversations — lexical filter in Python to
        # avoid SQL injection and keep SQLite portable.
        rows = conn.execute(
            """
            SELECT id, conversation_id, role, content, created_at
            FROM messages
            ORDER BY created_at DESC
            LIMIT 200
            """
        ).fetchall()
    except Exception:
        return []
    finally:
        conn.close()

    hits: list[dict[str, Any]] = []
    for row in rows:
        content = str(row["content"] or "").strip()
        if not content:
            continue
        score = _score_text(query, content, str(row["role"] or ""))
        if query and score <= 0:
            continue
        hits.append(
            {
                "id": f"msg:{row['id']}",
                "domain": "episodic",
                "text": content[:500],
                "score": float(score if query else 0.4),
                "confidence": 0.55,
                "source": f"ayat_os.db/messages/{row['conversation_id']}",
                "ts": row["created_at"],
                "meta": {"role": row["role"], "conversation_id": row["conversation_id"]},
            }
        )
    hits.sort(key=lambda r: -r["score"])
    return hits[: max(1, limit)]


def retrieve(
    query: str,
    domains: list[str] | None = None,
    limit: int = 8,
) -> list[dict[str, Any]]:
    """Cross-domain retrieval with provenance. Empty query → recent samples."""
    wanted = [d for d in (domains or list(DOMAINS)) if d in DOMAINS]
    if not wanted:
        wanted = list(DOMAINS)
    per = max(1, int(limit))
    out: list[dict[str, Any]] = []
    if "personal" in wanted or "project" in wanted:
        personal = _personal_hits(query, per * 2)
        if "personal" in wanted:
            out.extend(r for r in personal if r["domain"] == "personal")
        if "project" in wanted:
            out.extend(r for r in personal if r["domain"] == "project")
    if "episodic" in wanted:
        out.extend(_episodic_hits(query, per))
    # working domain reserved for live session context (filled by callers)
    out.sort(key=lambda r: (-r["score"], str(r.get("ts") or "")))
    return out[:per]


def write(
    text: str,
    *,
    domain: str = "personal",
    key: str | None = None,
    category: str = "notes",
    approved: bool = False,
) -> dict[str, Any]:
    """Write personal facts only when approved. Episodic writes go through chat."""
    text = (text or "").strip()
    if not text:
        return {"ok": False, "error": "Empty memory text"}
    if domain == "personal":
        if not approved:
            return {
                "ok": False,
                "status": "APPROVAL_REQUIRED",
                "error": "Personal memory writes require approved=true",
            }
        from memory.memory_manager import remember

        safe_key = (key or f"note_{int(time.time())}").strip() or f"note_{int(time.time())}"
        msg = remember(safe_key, text[:500], category=category)
        return {
            "ok": True,
            "domain": "personal",
            "id": f"lt:{category}/{safe_key}",
            "message": msg,
        }
    if domain == "episodic":
        return {
            "ok": False,
            "error": "Episodic memory is written by the conversation store, not this façade",
        }
    return {"ok": False, "error": f"Unsupported write domain: {domain}"}


def correct(entry_id: str, new_text: str, *, approved: bool = False) -> dict[str, Any]:
    if not approved:
        return {"ok": False, "status": "APPROVAL_REQUIRED", "error": "Correction requires approved=true"}
    if not entry_id.startswith("lt:"):
        return {"ok": False, "error": "Only long-term personal entries can be corrected here"}
    try:
        cat_key = entry_id[3:]
        category, key = cat_key.split("/", 1)
    except ValueError:
        return {"ok": False, "error": "Malformed entry id"}
    return write(new_text, domain="personal", key=key, category=category, approved=True)


def delete(entry_id: str, *, approved: bool = False) -> dict[str, Any]:
    if not approved:
        return {"ok": False, "status": "APPROVAL_REQUIRED", "error": "Delete requires approved=true"}
    if not entry_id.startswith("lt:"):
        return {"ok": False, "error": "Only long-term personal entries can be deleted here"}
    try:
        cat_key = entry_id[3:]
        category, key = cat_key.split("/", 1)
    except ValueError:
        return {"ok": False, "error": "Malformed entry id"}
    from memory.memory_manager import forget

    return {"ok": True, "message": forget(key, category=category), "id": entry_id}


def status() -> dict[str, Any]:
    from memory.memory_manager import all_entries_for_ui

    personal = all_entries_for_ui()
    return {
        "ok": True,
        "domains": list(DOMAINS),
        "personal_entries": len(personal),
        "engines": {
            "long_term_json": True,
            "chat_sqlite": True,
            "vector_db": False,
            "note": "Phase E façade only — no Mem0/Qdrant installed",
        },
    }
