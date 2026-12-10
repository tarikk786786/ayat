"""SQLite persistence for AYAT EVOLVE candidates and runs."""
from __future__ import annotations

import json
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any

from core.migrations import DB_PATH, run_migrations


def _conn(db_path: Path = DB_PATH) -> sqlite3.Connection:
    run_migrations(db_path)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def upsert_candidate(row: dict[str, Any], db_path: Path = DB_PATH) -> dict[str, Any]:
    now = time.time()
    dedupe = str(row["dedupe_key"])
    conn = _conn(db_path)
    try:
        existing = conn.execute("SELECT id, first_seen FROM evolve_candidates WHERE dedupe_key=?", (dedupe,)).fetchone()
        if existing:
            cid = existing["id"]
            first = float(existing["first_seen"])
            conn.execute(
                """
                UPDATE evolve_candidates SET
                  name=?, category=?, source=?, url=?, description=?, license=?, version=?,
                  stars=?, status=?, score_total=?, scores_json=?, why_ayat=?, ayat_module=?,
                  raw_json=?, last_seen=?, decision_note=?
                WHERE id=?
                """,
                (
                    row.get("name", ""),
                    row.get("category", "general"),
                    row.get("source", ""),
                    row.get("url", ""),
                    row.get("description", ""),
                    row.get("license", ""),
                    row.get("version", ""),
                    int(row.get("stars") or 0),
                    row.get("status", "discovered"),
                    float(row.get("score_total") or 0),
                    json.dumps(row.get("scores") or {}),
                    row.get("why_ayat", ""),
                    row.get("ayat_module", ""),
                    json.dumps(row.get("raw") or {})[:4000],
                    now,
                    row.get("decision_note", ""),
                    cid,
                ),
            )
        else:
            cid = f"ev_{uuid.uuid4().hex[:12]}"
            first = now
            conn.execute(
                """
                INSERT INTO evolve_candidates (
                  id, dedupe_key, name, category, source, url, description, license, version,
                  stars, status, score_total, scores_json, why_ayat, ayat_module, raw_json,
                  first_seen, last_seen, decision_note
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    cid,
                    dedupe,
                    row.get("name", ""),
                    row.get("category", "general"),
                    row.get("source", ""),
                    row.get("url", ""),
                    row.get("description", ""),
                    row.get("license", ""),
                    row.get("version", ""),
                    int(row.get("stars") or 0),
                    row.get("status", "discovered"),
                    float(row.get("score_total") or 0),
                    json.dumps(row.get("scores") or {}),
                    row.get("why_ayat", ""),
                    row.get("ayat_module", ""),
                    json.dumps(row.get("raw") or {})[:4000],
                    first,
                    now,
                    row.get("decision_note", ""),
                ),
            )
        conn.commit()
        return get_candidate(cid, db_path=db_path) or {"id": cid}
    finally:
        conn.close()


def get_candidate(cid: str, db_path: Path = DB_PATH) -> dict[str, Any] | None:
    conn = _conn(db_path)
    try:
        row = conn.execute("SELECT * FROM evolve_candidates WHERE id=?", (cid,)).fetchone()
        return _row_to_candidate(row) if row else None
    finally:
        conn.close()


def list_candidates(
    *,
    status: str = "",
    limit: int = 50,
    db_path: Path = DB_PATH,
) -> list[dict[str, Any]]:
    conn = _conn(db_path)
    try:
        lim = max(1, min(int(limit), 200))
        if status:
            rows = conn.execute(
                "SELECT * FROM evolve_candidates WHERE status=? ORDER BY score_total DESC, last_seen DESC LIMIT ?",
                (status, lim),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM evolve_candidates ORDER BY score_total DESC, last_seen DESC LIMIT ?",
                (lim,),
            ).fetchall()
        return [_row_to_candidate(r) for r in rows]
    finally:
        conn.close()


def set_candidate_status(cid: str, status: str, note: str = "", db_path: Path = DB_PATH) -> dict[str, Any] | None:
    conn = _conn(db_path)
    try:
        cur = conn.execute(
            "UPDATE evolve_candidates SET status=?, decision_note=?, last_seen=? WHERE id=?",
            (status, note[:500], time.time(), cid),
        )
        conn.commit()
        if cur.rowcount <= 0:
            return None
    finally:
        conn.close()
    return get_candidate(cid, db_path=db_path)


def record_run(kind: str, status: str, sources: dict, summary: dict, error: str = "", db_path: Path = DB_PATH) -> dict[str, Any]:
    rid = f"run_{uuid.uuid4().hex[:10]}"
    now = time.time()
    conn = _conn(db_path)
    try:
        conn.execute(
            """
            INSERT INTO evolve_runs (id, kind, started_at, finished_at, status, sources_json, summary_json, error)
            VALUES (?,?,?,?,?,?,?,?)
            """,
            (rid, kind, now, now, status, json.dumps(sources)[:2000], json.dumps(summary)[:4000], error[:500]),
        )
        conn.commit()
    finally:
        conn.close()
    return {"id": rid, "kind": kind, "status": status, "sources": sources, "summary": summary, "error": error}


def list_runs(limit: int = 20, db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    conn = _conn(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM evolve_runs ORDER BY started_at DESC LIMIT ?",
            (max(1, min(limit, 100)),),
        ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            for k in ("sources_json", "summary_json"):
                try:
                    d[k.replace("_json", "")] = json.loads(d.pop(k) or "{}")
                except Exception:
                    d[k.replace("_json", "")] = {}
            out.append(d)
        return out
    finally:
        conn.close()


def upsert_capability(key: str, area: str, module_path: str, status: str, notes: str = "", db_path: Path = DB_PATH) -> None:
    conn = _conn(db_path)
    try:
        conn.execute(
            """
            INSERT INTO evolve_capability_map (key, area, module_path, status, notes, updated_at)
            VALUES (?,?,?,?,?,?)
            ON CONFLICT(key) DO UPDATE SET
              area=excluded.area, module_path=excluded.module_path, status=excluded.status,
              notes=excluded.notes, updated_at=excluded.updated_at
            """,
            (key, area, module_path, status, notes, time.time()),
        )
        conn.commit()
    finally:
        conn.close()


def list_capability_map(db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    conn = _conn(db_path)
    try:
        rows = conn.execute("SELECT * FROM evolve_capability_map ORDER BY area, key").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def _row_to_candidate(row: sqlite3.Row) -> dict[str, Any]:
    d = dict(row)
    try:
        d["scores"] = json.loads(d.pop("scores_json") or "{}")
    except Exception:
        d["scores"] = {}
        d.pop("scores_json", None)
    try:
        d["raw"] = json.loads(d.pop("raw_json") or "{}")
    except Exception:
        d["raw"] = {}
        d.pop("raw_json", None)
    return d
