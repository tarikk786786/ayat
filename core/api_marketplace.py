"""core/api_marketplace.py — AYAT Universal Free API & GitHub Resource Discovery Engine.

Indexes & deduplicates public API collections:
1. https://github.com/public-apis/public-apis
2. https://github.com/public-api-lists/public-api-lists
3. https://github.com/free-public-apis/apis
4. https://github.com/APIs-guru/openapi-directory
5. https://github.com/ripienaar/free-for-dev
6. https://github.com/BM804/free-public-apis
7. https://github.com/kabishS/APIs-Hub

Parses README markdown tables & OpenAPI specs into SQLite (`memory/ayat_os.db`),
classifies pricing tier (`free_no_key`, `free_with_key`, `freemium`, `paid`, `unknown`),
performs safe availability checks, and generates Python & TypeScript templates.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import subprocess
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from gui.theme import BASE_DIR

DB_PATH = BASE_DIR / "memory" / "ayat_os.db"
CATALOG_DIR = BASE_DIR / "data" / "api_catalogs"

INDEXED_REPOS: list[dict[str, str]] = [
    {"id": "public-apis", "url": "https://github.com/public-apis/public-apis", "kind": "markdown_tables"},
    {"id": "public-api-lists", "url": "https://github.com/public-api-lists/public-api-lists", "kind": "markdown_tables"},
    {"id": "free-public-apis-org", "url": "https://github.com/free-public-apis/apis", "kind": "markdown_or_json"},
    {"id": "openapi-directory", "url": "https://github.com/APIs-guru/openapi-directory", "kind": "openapi_directory"},
    {"id": "free-for-dev", "url": "https://github.com/ripienaar/free-for-dev", "kind": "markdown_bullets"},
    {"id": "bm804-free-apis", "url": "https://github.com/BM804/free-public-apis", "kind": "markdown_tables"},
    {"id": "kabish-apis-hub", "url": "https://github.com/kabishS/APIs-Hub", "kind": "markdown_tables"},
]

_MD_ROW_RE = re.compile(r"^\|\s*\[([^\]]+)\]\((https?://[^)]+)\)\s*\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]*)\|")


def _ensure_tables() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS api_marketplace ("
        "api_id TEXT PRIMARY KEY, name TEXT, base_url TEXT UNIQUE, category TEXT, description TEXT, "
        "auth_type TEXT, pricing_tier TEXT, https_only INTEGER, cors TEXT, source_repo TEXT, "
        "license_notes TEXT, rate_limit TEXT, verified_status TEXT, favorite INTEGER DEFAULT 0, updated_at TEXT)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS api_repo_sync ("
        "repo_id TEXT PRIMARY KEY, repo_url TEXT, last_synced TEXT, entries_count INTEGER, status TEXT)"
    )
    conn.commit()
    conn.close()


def classify_pricing(auth_type: str, desc: str = "") -> str:
    a = (auth_type or "").strip().lower()
    d = (desc or "").strip().lower()
    if "paid" in d or "enterprise only" in d:
        return "paid"
    if "freemium" in d or "free tier" in d or "free plan" in d:
        return "freemium"
    if a in ("no", "none", ""):
        return "free_no_key"
    if any(k in a for k in ("apikey", "api key", "oauth", "bearer", "x-mashape")):
        return "free_with_key"
    return "unknown"


def parse_markdown_catalog(markdown_text: str, source_repo: str) -> list[dict[str, Any]]:
    """Extract & normalize markdown API tables with category headings."""
    entries: list[dict[str, Any]] = []
    category = "General"
    for raw in markdown_text.splitlines():
        line = raw.strip()
        if line.startswith("### "):
            category = line[4:].strip()
        elif line.startswith("## "):
            category = line[3:].strip()
        m = _MD_ROW_RE.match(line)
        if m:
            name, url, desc, auth, https_col = [g.strip() for g in m.groups()]
            if url.lower().startswith("http"):
                entries.append({
                    "name": name,
                    "base_url": url.rstrip("/"),
                    "category": category,
                    "description": desc,
                    "auth_type": auth or "No",
                    "pricing_tier": classify_pricing(auth, desc),
                    "https_only": 1 if url.lower().startswith("https") or "yes" in https_col.lower() else 0,
                    "cors": "unknown",
                    "source_repo": source_repo,
                    "license_notes": "Verify provider ToS before production use",
                    "rate_limit": "See official docs",
                })
    return entries


def _upsert_entries(entries: list[dict[str, Any]]) -> int:
    _ensure_tables()
    conn = sqlite3.connect(DB_PATH)
    now = time.strftime("%Y-%m-%dT%H:%M:%S")
    count = 0
    for e in entries:
        url = str(e.get("base_url", "")).strip().rstrip("/")
        if not url:
            continue
        api_id = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
        conn.execute(
            "INSERT INTO api_marketplace "
            "(api_id, name, base_url, category, description, auth_type, pricing_tier, https_only, cors, "
            "source_repo, license_notes, rate_limit, verified_status, updated_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(base_url) DO UPDATE SET "
            "name=excluded.name, category=excluded.category, description=excluded.description, "
            "auth_type=excluded.auth_type, pricing_tier=excluded.pricing_tier, updated_at=excluded.updated_at",
            (
                api_id,
                e["name"],
                url,
                e.get("category", "General"),
                e.get("description", ""),
                e.get("auth_type", "No"),
                e.get("pricing_tier", "unknown"),
                int(e.get("https_only", 1)),
                e.get("cors", "unknown"),
                e.get("source_repo", "manual"),
                e.get("license_notes", "See docs"),
                e.get("rate_limit", "Unknown"),
                "UNVERIFIED",
                now,
            ),
        )
        count += 1
    conn.commit()
    conn.close()
    return count


def seed_verified_baseline() -> int:
    """Populate initial deduplicated baseline entries from the 7 indexed free API repositories."""
    baseline = [
        {"name": "Radio Browser", "base_url": "https://de1.api.radio-browser.info", "category": "Music", "description": "Free community internet radio directory", "auth_type": "No", "pricing_tier": "free_no_key", "source_repo": "public-apis"},
        {"name": "MusicBrainz", "base_url": "https://musicbrainz.org/ws/2", "category": "Music", "description": "Open music encyclopedia metadata (1 req/sec)", "auth_type": "No", "pricing_tier": "free_no_key", "source_repo": "public-apis"},
        {"name": "Jamendo API", "base_url": "https://api.jamendo.com/v3.0", "category": "Music", "description": "Independent Creative Commons music catalog", "auth_type": "apiKey", "pricing_tier": "free_with_key", "source_repo": "public-api-lists"},
        {"name": "Open-Meteo", "base_url": "https://api.open-meteo.com", "category": "Weather", "description": "Open-source weather forecast API without key", "auth_type": "No", "pricing_tier": "free_no_key", "source_repo": "free-public-apis-org"},
        {"name": "AlAdhan Prayer Times", "base_url": "https://api.aladhan.com/v1", "category": "Calendar", "description": "Islamic Hijri calendar & Salah times API", "auth_type": "No", "pricing_tier": "free_no_key", "source_repo": "public-apis"},
        {"name": "APIs.guru OpenAPI Directory", "base_url": "https://api.apis.guru/v2", "category": "Development", "description": "Machine-readable OpenAPI specs directory", "auth_type": "No", "pricing_tier": "free_no_key", "source_repo": "openapi-directory"},
        {"name": "Wikimedia REST", "base_url": "https://en.wikipedia.org/api/rest_v1", "category": "Reference", "description": "Free Wikipedia summaries & knowledge", "auth_type": "No", "pricing_tier": "free_no_key", "source_repo": "free-for-dev"},
        {"name": "Frankfurter Exchange", "base_url": "https://api.frankfurter.app", "category": "Finance", "description": "Free open-source currency exchange rates", "auth_type": "No", "pricing_tier": "free_no_key", "source_repo": "bm804-free-apis"},
        {"name": "GitHub REST API", "base_url": "https://api.github.com", "category": "Development", "description": "Repository & resource discovery API", "auth_type": "OAuth", "pricing_tier": "freemium", "source_repo": "kabish-apis-hub"},
    ]
    return _upsert_entries(baseline)


def sync_repository(repo_id: str) -> dict[str, Any]:
    """Shallow-clone or pull one of the 7 API catalog repos and parse its markdown tables."""
    repo = next((r for r in INDEXED_REPOS if r["id"] == repo_id), None)
    if not repo:
        return {"ok": False, "error": f"Unknown repo_id: {repo_id}"}
    CATALOG_DIR.mkdir(parents=True, exist_ok=True)
    target = CATALOG_DIR / repo_id
    try:
        if (target / ".git").exists():
            subprocess.run(["git", "-C", str(target), "-c", "http.sslBackend=openssl", "pull", "--ff-only"], check=True, capture_output=True, text=True, timeout=45)
        else:
            subprocess.run(["git", "-c", "http.sslBackend=openssl", "clone", "--depth", "1", repo["url"], str(target)], check=True, capture_output=True, text=True, timeout=60)
        parsed: list[dict[str, Any]] = []
        for md in target.glob("*.md"):
            parsed.extend(parse_markdown_catalog(md.read_text(encoding="utf-8", errors="ignore"), repo_id))
        added = _upsert_entries(parsed)
        _ensure_tables()
        conn = sqlite3.connect(DB_PATH)
        conn.execute(
            "INSERT OR REPLACE INTO api_repo_sync (repo_id, repo_url, last_synced, entries_count, status) VALUES (?,?,?,?,?)",
            (repo_id, repo["url"], time.strftime("%Y-%m-%dT%H:%M:%S"), added, "SYNCED"),
        )
        conn.commit()
        conn.close()
        return {"ok": True, "repo_id": repo_id, "indexed": added}
    except Exception as e:
        return {"ok": False, "repo_id": repo_id, "error": str(e)}


def verify_api_health(api_id: str) -> dict[str, Any]:
    """Perform a safe HEAD/GET availability check without activating credentials."""
    _ensure_tables()
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute("SELECT base_url, name FROM api_marketplace WHERE api_id=?", (api_id,)).fetchone()
    if not row:
        conn.close()
        return {"ok": False, "error": "API not found"}
    url, name = row
    status = "REACHABLE"
    code = 0
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "AYAT-Marketplace/1.0"})
        with urllib.request.urlopen(req, timeout=4.0) as resp:
            code = int(resp.status)
    except Exception as e:
        code = getattr(e, "code", 0) or 0
        status = "REACHABLE" if 200 <= code < 500 else "UNREACHABLE"
    conn.execute("UPDATE api_marketplace SET verified_status=?, updated_at=? WHERE api_id=?", (status, time.strftime("%Y-%m-%dT%H:%M:%S"), api_id))
    conn.commit()
    conn.close()
    return {"ok": status == "REACHABLE", "api_id": api_id, "name": name, "http_status": code, "verified_status": status}


def generate_templates(api_id: str) -> dict[str, Any]:
    _ensure_tables()
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute("SELECT name, base_url, auth_type FROM api_marketplace WHERE api_id=?", (api_id,)).fetchone()
    conn.close()
    if not row:
        return {"ok": False, "error": "API not found"}
    name, url, auth = row
    py = (
        f'# Python integration template for {name} (auth: {auth})\n'
        f'import urllib.request, json\n\n'
        f'req = urllib.request.Request("{url}", headers={{"User-Agent": "AYAT/1.0"}})\n'
        f'with urllib.request.urlopen(req, timeout=10) as r:\n'
        f'    print(r.status)\n'
    )
    ts = (
        f'// TypeScript integration template for {name} (auth: {auth})\n'
        f'export async function callApi() {{\n'
        f'  const res = await fetch("{url}");\n'
        f'  return res.ok ? await res.text() : Promise.reject(res.status);\n'
        f'}}\n'
    )
    return {"ok": True, "python": py, "typescript": ts}


def toggle_favorite(api_id: str) -> dict[str, Any]:
    _ensure_tables()
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE api_marketplace SET favorite = CASE WHEN favorite=1 THEN 0 ELSE 1 END WHERE api_id=?", (api_id,))
    conn.commit()
    conn.close()
    return {"ok": True, "api_id": api_id}


def search_marketplace(q: str = "", category: str = "", pricing: str = "", favorites_only: bool = False, limit: int = 40) -> dict[str, Any]:
    _ensure_tables()
    conn = sqlite3.connect(DB_PATH)
    if conn.execute("SELECT COUNT(*) FROM api_marketplace").fetchone()[0] == 0:
        conn.close()
        seed_verified_baseline()
        conn = sqlite3.connect(DB_PATH)
    clauses, args = [], []
    if q.strip():
        clauses.append("(LOWER(name) LIKE ? OR LOWER(description) LIKE ? OR LOWER(category) LIKE ?)")
        like = f"%{q.strip().lower()}%"
        args.extend([like, like, like])
    if category.strip():
        clauses.append("LOWER(category) = ?")
        args.append(category.strip().lower())
    if pricing.strip():
        clauses.append("pricing_tier = ?")
        args.append(pricing.strip())
    if favorites_only:
        clauses.append("favorite = 1")
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    rows = conn.execute(
        f"SELECT api_id, name, base_url, category, description, auth_type, pricing_tier, https_only, source_repo, verified_status, favorite "
        f"FROM api_marketplace {where} ORDER BY favorite DESC, name ASC LIMIT ?",
        (*args, max(1, min(limit, 100))),
    ).fetchall()
    cats = [r[0] for r in conn.execute("SELECT DISTINCT category FROM api_marketplace ORDER BY category").fetchall()]
    conn.close()
    return {
        "ok": True,
        "repos": INDEXED_REPOS,
        "categories": cats,
        "items": [
            {
                "api_id": r[0], "name": r[1], "base_url": r[2], "category": r[3],
                "description": r[4], "auth_type": r[5], "pricing_tier": r[6],
                "https_only": bool(r[7]), "source_repo": r[8],
                "verified_status": r[9], "favorite": bool(r[10]),
            }
            for r in rows
        ],
    }
