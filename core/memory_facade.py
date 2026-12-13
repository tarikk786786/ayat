"""core/memory_facade.py — Unified 9-Layer Memory & Knowledge Engine for AYAT.

Unifies:
1. Conversation context & episodic messages (`ayat_os.db/messages`)
2. Short-term / working memory (bounded process-local buffer with TTL)
3. Long-term user-approved personal facts (`memory/long_term.json`)
4. Semantic/vector retrieval (pluggable local TF-IDF/cosine similarity index in `semantic_memories`)
5. Project memory (`long_term.json/projects`)
6. Task memory (`core/orin_control_plane.py` + `memory/tasks/`)
7. Tool & action history (`unified_events`)
8. Knowledge & research library (`data/obsidian_vault/*.md` + `evolve_candidates`)
9. Preferences & personalization (`long_term.json/preferences`)

Includes conflict detection, duplicate detection, sensitive entry encryption,
retention/expiry cleanup, and export/backup helpers.
"""
from __future__ import annotations

import base64
import hashlib
import json
import math
import re
import sqlite3
import time
from collections import Counter
from pathlib import Path
from typing import Any

from core.migrations import DB_PATH, run_migrations
from core.paths import data_dir

DOMAINS = (
    "personal",
    "episodic",
    "project",
    "working",
    "short_term",
    "semantic",
    "task",
    "tool_history",
    "knowledge",
    "preferences",
)

_CATEGORY_TO_DOMAIN = {
    "identity": "personal",
    "preferences": "preferences",
    "relationships": "personal",
    "wishes": "personal",
    "notes": "personal",
    "projects": "project",
}

_SHORT_TERM: list[dict[str, Any]] = []


def _tokenize(text: str) -> list[str]:
    return [w for w in re.split(r"[^\w]+", (text or "").lower()) if len(w) > 1]


def _score_text(query: str, *parts: str) -> float:
    words = _tokenize(query)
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


def _cosine_sim(a: dict[str, float], b: dict[str, float]) -> float:
    if not a or not b:
        return 0.0
    common = set(a) & set(b)
    if not common:
        return 0.0
    dot = sum(a[k] * b[k] for k in common)
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def _derive_fernet_key() -> bytes:
    """Derive a deterministic local Fernet key from secretstore / machine key."""
    seed = ""
    try:
        from core.secretstore import get_secret
        seed = str(get_secret("memory_enc_seed") or "")
    except Exception:
        seed = ""
    if not seed:
        seed = str(data_dir().resolve()) + "|ayat-local-memory-v1"
    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


def _encrypt_text(plain: str) -> str:
    try:
        from cryptography.fernet import Fernet
        return Fernet(_derive_fernet_key()).encrypt(plain.encode("utf-8")).decode("ascii")
    except Exception:
        return base64.b64encode(plain.encode("utf-8")).decode("ascii")


def _decrypt_text(token: str) -> str:
    try:
        from cryptography.fernet import Fernet
        return Fernet(_derive_fernet_key()).decrypt(token.encode("ascii")).decode("utf-8")
    except Exception:
        try:
            return base64.b64decode(token.encode("ascii")).decode("utf-8")
        except Exception:
            return "[ENCRYPTED_UNREADABLE]"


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
                    "confidence": 0.85 if cat == "identity" else 0.72,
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


def _semantic_hits(query: str, limit: int, db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    run_migrations(db_path)
    now = time.time()
    q_tf = {k: float(v) for k, v in Counter(_tokenize(query)).items()}
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            "SELECT id, layer, text, tokens_json, source, sensitivity, encrypted, updated_at, expires_at FROM semantic_memories"
        ).fetchall()
    finally:
        conn.close()

    out: list[dict[str, Any]] = []
    for r in rows:
        exp = float(r["expires_at"] or 0.0)
        if exp and now > exp:
            continue
        try:
            tok_vec = json.loads(r["tokens_json"] or "{}")
        except Exception:
            tok_vec = {}
        sim = _cosine_sim(q_tf, tok_vec) if q_tf else 0.5
        if query and sim <= 0.0:
            continue
        txt = _decrypt_text(r["text"]) if r["encrypted"] else r["text"]
        out.append(
            {
                "id": r["id"],
                "domain": "semantic",
                "text": txt[:500],
                "score": round(float(sim * 3.0), 4),
                "confidence": 0.78,
                "source": r["source"],
                "ts": r["updated_at"],
                "meta": {"layer": r["layer"], "sensitivity": r["sensitivity"], "encrypted": bool(r["encrypted"])},
            }
        )
    out.sort(key=lambda x: -x["score"])
    return out[: max(1, limit)]


def _task_hits(query: str, limit: int) -> list[dict[str, Any]]:
    try:
        from core.orin_control_plane import list_recent_tasks
        tasks = list_recent_tasks(limit=30)
    except Exception:
        return []
    hits: list[dict[str, Any]] = []
    for t in tasks:
        title = str(t.get("title") or "")
        score = _score_text(query, title, str(t.get("agent_id") or ""), str(t.get("status") or ""))
        if query and score <= 0:
            continue
        hits.append(
            {
                "id": f"task:{t.get('id')}",
                "domain": "task",
                "text": f"[{t.get('agent_id')}] {title} ({t.get('status')})",
                "score": float(score if query else 0.45),
                "confidence": 0.8,
                "source": "ayat_os.db/tasks",
                "ts": t.get("created_at") or "",
                "meta": {"status": t.get("status"), "agent_id": t.get("agent_id")},
            }
        )
    hits.sort(key=lambda r: -r["score"])
    return hits[: max(1, limit)]


def _tool_history_hits(query: str, limit: int, db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    try:
        from core.event_bus import list_events
        events = list_events(limit=60, db_path=db_path)
    except Exception:
        return []
    hits: list[dict[str, Any]] = []
    for ev in events:
        summary = str(ev.get("summary") or ev.get("topic") or "")
        score = _score_text(query, summary, str(ev.get("component") or ""), str(ev.get("action") or ""))
        if query and score <= 0:
            continue
        hits.append(
            {
                "id": f"tool:{ev.get('event_id')}",
                "domain": "tool_history",
                "text": summary[:300],
                "score": float(score if query else 0.35),
                "confidence": 0.9,
                "source": "ayat_os.db/unified_events",
                "ts": ev.get("ts") or "",
                "meta": {"component": ev.get("component"), "status": ev.get("status")},
            }
        )
    hits.sort(key=lambda r: -r["score"])
    return hits[: max(1, limit)]


def _knowledge_hits(query: str, limit: int) -> list[dict[str, Any]]:
    vault = data_dir() / "data" / "obsidian_vault"
    if not vault.exists():
        return []
    hits: list[dict[str, Any]] = []
    for md in sorted(vault.glob("*.md"))[:50]:
        try:
            body = md.read_text(encoding="utf-8", errors="ignore")[:1200]
        except Exception:
            continue
        score = _score_text(query, md.stem, body)
        if query and score <= 0:
            continue
        hits.append(
            {
                "id": f"vault:{md.stem}",
                "domain": "knowledge",
                "text": f"{md.stem}: {body[:260]}",
                "score": float(score if query else 0.5),
                "confidence": 0.75,
                "source": f"data/obsidian_vault/{md.name}",
                "ts": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(md.stat().st_mtime)),
                "meta": {"file": md.name},
            }
        )
    hits.sort(key=lambda r: -r["score"])
    return hits[: max(1, limit)]


def _short_term_hits(query: str, limit: int) -> list[dict[str, Any]]:
    now = time.time()
    out: list[dict[str, Any]] = []
    for item in reversed(_SHORT_TERM):
        if item.get("expires_at") and now > item["expires_at"]:
            continue
        score = _score_text(query, item["text"])
        if query and score <= 0:
            continue
        out.append(
            {
                "id": item["id"],
                "domain": "short_term",
                "text": item["text"],
                "score": float(score if query else 0.6),
                "confidence": 0.65,
                "source": "memory/short_term_buffer",
                "ts": item["ts"],
                "meta": {},
            }
        )
    return out[: max(1, limit)]


def retrieve(
    query: str,
    domains: list[str] | None = None,
    limit: int = 8,
    *,
    db_path: Path = DB_PATH,
) -> list[dict[str, Any]]:
    """Cross-domain retrieval across AYAT's 9 memory layers with provenance."""
    wanted = [d for d in (domains or ["personal", "project", "episodic", "semantic"]) if d in DOMAINS]
    if not wanted:
        wanted = ["personal", "project", "episodic", "semantic"]
    per = max(1, int(limit))
    out: list[dict[str, Any]] = []

    if any(d in wanted for d in ("personal", "project", "preferences")):
        personal = _personal_hits(query, per * 2)
        if "personal" in wanted:
            out.extend(r for r in personal if r["domain"] in ("personal", "preferences"))
        if "preferences" in wanted and "personal" not in wanted:
            out.extend(r for r in personal if r["domain"] == "preferences")
        if "project" in wanted:
            out.extend(r for r in personal if r["domain"] == "project")
    if "episodic" in wanted:
        out.extend(_episodic_hits(query, per))
    if "semantic" in wanted:
        out.extend(_semantic_hits(query, per, db_path=db_path))
    if "short_term" in wanted or "working" in wanted:
        out.extend(_short_term_hits(query, per))
    if "task" in wanted:
        out.extend(_task_hits(query, per))
    if "tool_history" in wanted:
        out.extend(_tool_history_hits(query, per, db_path=db_path))
    if "knowledge" in wanted:
        out.extend(_knowledge_hits(query, per))

    out.sort(key=lambda r: (-r["score"], str(r.get("ts") or "")))
    return out[:per]


def index_semantic(
    entry_id: str,
    text: str,
    *,
    layer: str = "semantic",
    source: str = "memory_facade",
    sensitivity: str = "normal",
    ttl_seconds: float = 0.0,
    db_path: Path = DB_PATH,
) -> dict[str, Any]:
    """Index a text item into the local SQLite semantic similarity store."""
    run_migrations(db_path)
    clean = (text or "").strip()
    if not clean:
        return {"ok": False, "error": "Empty text"}
    tf = {k: float(v) for k, v in Counter(_tokenize(clean)).items()}
    encrypted = sensitivity == "sensitive"
    stored_text = _encrypt_text(clean) if encrypted else clean[:1000]
    now = time.strftime("%Y-%m-%dT%H:%M:%S")
    exp = (time.time() + ttl_seconds) if ttl_seconds > 0 else 0.0
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute(
            """
            INSERT INTO semantic_memories (id, layer, text, tokens_json, source, sensitivity, encrypted, updated_at, expires_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                layer=excluded.layer, text=excluded.text, tokens_json=excluded.tokens_json,
                source=excluded.source, sensitivity=excluded.sensitivity, encrypted=excluded.encrypted,
                updated_at=excluded.updated_at, expires_at=excluded.expires_at
            """,
            (entry_id, layer, stored_text, json.dumps(tf), source, sensitivity, 1 if encrypted else 0, now, exp),
        )
        conn.commit()
    finally:
        conn.close()
    return {"ok": True, "id": entry_id, "encrypted": encrypted}


def write(
    text: str,
    *,
    domain: str = "personal",
    key: str | None = None,
    category: str = "notes",
    approved: bool = False,
    overwrite: bool = False,
    sensitivity: str = "normal",
    ttl_seconds: float = 0.0,
    db_path: Path = DB_PATH,
) -> dict[str, Any]:
    """Write memory with approval, conflict detection, duplicate detection & optional semantic indexing."""
    text = (text or "").strip()
    if not text:
        return {"ok": False, "error": "Empty memory text"}

    if domain in ("short_term", "working"):
        item = {
            "id": f"st:{key or int(time.time() * 1000)}",
            "text": text[:500],
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "expires_at": (time.time() + (ttl_seconds or 3600.0)),
        }
        _SHORT_TERM.append(item)
        if len(_SHORT_TERM) > 80:
            del _SHORT_TERM[:-80]
        return {"ok": True, "domain": domain, "id": item["id"]}

    if domain in ("personal", "project", "preferences"):
        if not approved:
            return {
                "ok": False,
                "status": "APPROVAL_REQUIRED",
                "error": "Personal memory writes require approved=true",
            }
        from memory.memory_manager import load_memory, remember

        target_cat = "projects" if domain == "project" else ("preferences" if domain == "preferences" else category)
        safe_key = (key or f"note_{int(time.time())}").strip() or f"note_{int(time.time())}"
        mem = load_memory()
        bucket = mem.get(target_cat) or {}

        # Conflict check against same key
        if safe_key in bucket and isinstance(bucket[safe_key], dict):
            prev_val = str(bucket[safe_key].get("value") or "").strip()
            if prev_val and prev_val.lower() != text.lower() and not overwrite:
                return {
                    "ok": False,
                    "status": "CONFLICT_DETECTED",
                    "id": f"lt:{target_cat}/{safe_key}",
                    "previous_value": prev_val,
                    "error": f"Existing value differs for '{target_cat}/{safe_key}'; pass overwrite=True or use correct()",
                }

        # Duplicate check against other keys in the same category
        norm_new = re.sub(r"\s+", " ", text.lower())
        for existing_k, existing_entry in bucket.items():
            if existing_k == safe_key or not isinstance(existing_entry, dict):
                continue
            prev_val = re.sub(r"\s+", " ", str(existing_entry.get("value") or "").lower().strip())
            if prev_val and prev_val == norm_new:
                return {
                    "ok": False,
                    "status": "DUPLICATE_DETECTED",
                    "duplicate_of": f"lt:{target_cat}/{existing_k}",
                    "error": f"Duplicate memory already stored under '{target_cat}/{existing_k}'",
                }

        msg = remember(safe_key, text[:500], category=target_cat)
        eid = f"lt:{target_cat}/{safe_key}"
        index_semantic(eid, text[:500], layer=domain, source="memory/long_term.json", sensitivity=sensitivity, db_path=db_path)
        return {
            "ok": True,
            "domain": domain,
            "id": eid,
            "message": msg,
        }

    if domain == "semantic":
        if not approved:
            return {"ok": False, "status": "APPROVAL_REQUIRED", "error": "Semantic writes require approved=true"}
        eid = f"sem:{key or int(time.time() * 1000)}"
        res = index_semantic(eid, text, layer="semantic", sensitivity=sensitivity, ttl_seconds=ttl_seconds, db_path=db_path)
        return {**res, "domain": "semantic"}

    if domain == "episodic":
        return {
            "ok": False,
            "error": "Episodic memory is written by the conversation store, not this façade",
        }
    return {"ok": False, "error": f"Unsupported write domain: {domain}"}


def correct(entry_id: str, new_text: str, *, approved: bool = False, db_path: Path = DB_PATH) -> dict[str, Any]:
    if not approved:
        return {"ok": False, "status": "APPROVAL_REQUIRED", "error": "Correction requires approved=true"}
    if not entry_id.startswith("lt:"):
        return {"ok": False, "error": "Only long-term personal entries can be corrected here"}
    try:
        cat_key = entry_id[3:]
        category, key = cat_key.split("/", 1)
    except ValueError:
        return {"ok": False, "error": "Malformed entry id"}
    domain = "project" if category == "projects" else ("preferences" if category == "preferences" else "personal")
    return write(new_text, domain=domain, key=key, category=category, approved=True, overwrite=True, db_path=db_path)


def delete(entry_id: str, *, approved: bool = False, db_path: Path = DB_PATH) -> dict[str, Any]:
    if not approved:
        return {"ok": False, "status": "APPROVAL_REQUIRED", "error": "Delete requires approved=true"}
    if entry_id.startswith("sem:"):
        run_migrations(db_path)
        conn = sqlite3.connect(str(db_path))
        try:
            conn.execute("DELETE FROM semantic_memories WHERE id = ?", (entry_id,))
            conn.commit()
        finally:
            conn.close()
        return {"ok": True, "id": entry_id, "message": "Deleted semantic memory"}
    if not entry_id.startswith("lt:"):
        return {"ok": False, "error": "Only long-term personal or semantic entries can be deleted here"}
    try:
        cat_key = entry_id[3:]
        category, key = cat_key.split("/", 1)
    except ValueError:
        return {"ok": False, "error": "Malformed entry id"}
    from memory.memory_manager import forget

    msg = forget(key, category=category)
    try:
        run_migrations(db_path)
        conn = sqlite3.connect(str(db_path))
        conn.execute("DELETE FROM semantic_memories WHERE id = ?", (entry_id,))
        conn.commit()
        conn.close()
    except Exception:
        pass
    return {"ok": True, "message": msg, "id": entry_id}


def purge_expired(db_path: Path = DB_PATH) -> dict[str, Any]:
    now = time.time()
    before_st = len(_SHORT_TERM)
    _SHORT_TERM[:] = [x for x in _SHORT_TERM if not x.get("expires_at") or x["expires_at"] > now]
    run_migrations(db_path)
    conn = sqlite3.connect(str(db_path))
    try:
        cur = conn.execute("DELETE FROM semantic_memories WHERE expires_at > 0 AND expires_at <= ?", (now,))
        conn.commit()
        removed_sem = cur.rowcount
    finally:
        conn.close()
    return {"ok": True, "purged_short_term": before_st - len(_SHORT_TERM), "purged_semantic": removed_sem}


def export_memory_bundle(db_path: Path = DB_PATH) -> dict[str, Any]:
    from memory.memory_manager import load_memory

    return {
        "ok": True,
        "exported_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "long_term": load_memory(),
        "semantic_count": len(_semantic_hits("", 500, db_path=db_path)),
        "knowledge_count": len(_knowledge_hits("", 200)),
    }


def status(db_path: Path = DB_PATH) -> dict[str, Any]:
    from memory.memory_manager import all_entries_for_ui

    personal = all_entries_for_ui()
    sem_cnt = len(_semantic_hits("", 500, db_path=db_path))
    return {
        "ok": True,
        "domains": list(DOMAINS),
        "personal_entries": len(personal),
        "semantic_entries": sem_cnt,
        "short_term_entries": len(_SHORT_TERM),
        "engines": {
            "long_term_json": True,
            "chat_sqlite": True,
            "local_semantic_sqlite": True,
            "obsidian_vault": (data_dir() / "data" / "obsidian_vault").exists(),
            "vector_db": "local-tfidf-sqlite",
        },
    }
