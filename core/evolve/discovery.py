"""Global discovery connectors for AYAT EVOLVE.

Uses official/public APIs. Records unavailable sources honestly.
"""
from __future__ import annotations

import hashlib
from typing import Any

import httpx

from core.capability_discovery import (
    discover_capabilities,
    search_github,
    search_huggingface,
    search_local,
    search_npm,
    search_pypi_package,
)

# Default research queries covering Evolve categories (not only AI chatbots).
DEFAULT_QUERIES: tuple[str, ...] = (
    "voice activity detection speech",
    "hindi hinglish tts asr",
    "mcp server agent tools",
    "local llm orchestration memory",
    "speech emotion recognition",
    "react three fiber avatar",
    "agent security sandbox",
)


def _dedupe_key(item: dict[str, Any]) -> str:
    raw = f"{item.get('source')}|{item.get('url') or item.get('name')}".lower().strip()
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:24]


def _normalize(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "name": str(item.get("name") or ""),
        "source": str(item.get("source") or ""),
        "type": str(item.get("type") or "unknown"),
        "description": str(item.get("description") or "")[:400],
        "url": str(item.get("url") or ""),
        "license": str(item.get("license") or ""),
        "version": str(item.get("version") or ""),
        "stars": int(item.get("stars") or 0),
        "install": str(item.get("install") or ""),
        "status": str(item.get("status") or ""),
        "dedupe_key": _dedupe_key(item),
        "raw": item,
    }


def probe_hacker_news(query: str = "AI agent", limit: int = 5, timeout: float = 8.0) -> dict[str, Any]:
    """Public Algolia HN API — no key required."""
    try:
        r = httpx.get(
            "https://hn.algolia.com/api/v1/search",
            params={"query": query, "tags": "story", "hitsPerPage": limit},
            timeout=timeout,
        )
        if r.status_code != 200:
            return {"ok": False, "source": "Hacker News", "error": f"HTTP {r.status_code}", "items": []}
        items = []
        for h in r.json().get("hits") or []:
            items.append({
                "name": h.get("title") or "HN story",
                "source": "Hacker News",
                "type": "discussion",
                "description": f"points={h.get('points')} comments={h.get('num_comments')}",
                "url": h.get("url") or f"https://news.ycombinator.com/item?id={h.get('objectID')}",
                "stars": int(h.get("points") or 0),
                "license": "",
            })
        return {"ok": True, "source": "Hacker News", "items": items}
    except Exception as exc:
        return {"ok": False, "source": "Hacker News", "error": f"{type(exc).__name__}: {exc}", "items": []}


def probe_arxiv(query: str = "speech recognition", limit: int = 3, timeout: float = 10.0) -> dict[str, Any]:
    """arXiv Atom API (public)."""
    try:
        r = httpx.get(
            "http://export.arxiv.org/api/query",
            params={"search_query": f"all:{query}", "start": 0, "max_results": limit},
            timeout=timeout,
            headers={"User-Agent": "AYAT-Evolve/1.0"},
        )
        if r.status_code != 200:
            return {"ok": False, "source": "arXiv", "error": f"HTTP {r.status_code}", "items": []}
        import re
        entries = re.findall(r"<entry>(.*?)</entry>", r.text, flags=re.S)
        items = []
        for entry in entries[:limit]:
            title = re.search(r"<title>(.*?)</title>", entry, flags=re.S)
            summary = re.search(r"<summary>(.*?)</summary>", entry, flags=re.S)
            link = re.search(r"<id>(.*?)</id>", entry)
            t = (title.group(1) if title else "arXiv paper").strip().replace("\n", " ")
            s = (summary.group(1) if summary else "").strip().replace("\n", " ")[:180]
            items.append({
                "name": t,
                "source": "arXiv",
                "type": "paper",
                "description": s,
                "url": (link.group(1) if link else "").strip(),
                "stars": 0,
                "license": "See paper",
            })
        return {"ok": True, "source": "arXiv", "items": items}
    except Exception as exc:
        return {"ok": False, "source": "arXiv", "error": f"{type(exc).__name__}: {exc}", "items": []}


def source_coverage() -> dict[str, Any]:
    """Honest map of what Evolve can and cannot access without keys."""
    return {
        "available_without_extra_keys": [
            "Local skills/actions",
            "GitHub Search API (rate-limited anonymously; better with GITHUB_TOKEN)",
            "Hugging Face models API",
            "npm registry",
            "PyPI",
            "Hacker News (Algolia)",
            "arXiv API",
        ],
        "needs_keys_or_permission": [
            "X / Twitter",
            "Reddit (official API)",
            "YouTube Data API",
            "Bluesky (app password)",
            "Product Hunt",
            "Google Search / Trends (Custom Search or Trends API)",
            "MCP registries (no single official universal API yet)",
        ],
        "policy": "Never claim a source was searched when it was unavailable.",
    }


def run_discovery(queries: list[str] | None = None, *, include_remote: bool = True) -> dict[str, Any]:
    """Run multi-source discovery and return normalized items + source health."""
    qs = [q.strip() for q in (queries or list(DEFAULT_QUERIES)) if q and q.strip()]
    if not qs:
        qs = list(DEFAULT_QUERIES)

    sources_health: dict[str, str] = {}
    items: list[dict[str, Any]] = []
    seen: set[str] = set()

    # Local always
    for q in qs[:3]:
        for it in search_local(q):
            norm = _normalize(it)
            if norm["dedupe_key"] not in seen:
                seen.add(norm["dedupe_key"])
                items.append(norm)
    sources_health["Local"] = "OK"

    if include_remote:
        for q in qs:
            for fn in (search_github, search_npm, search_huggingface):
                res = fn(q, limit=3)
                sources_health[res["source"]] = "OK" if res.get("ok") else str(res.get("error") or "ERROR")
                for it in res.get("items") or []:
                    norm = _normalize(it)
                    if norm["dedupe_key"] not in seen:
                        seen.add(norm["dedupe_key"])
                        items.append(norm)
            py = search_pypi_package(q.split()[0] if q else "")
            sources_health["PyPI"] = "OK" if py.get("ok") else str(py.get("error") or "NOT FOUND")
            for it in py.get("items") or []:
                norm = _normalize(it)
                if norm["dedupe_key"] not in seen:
                    seen.add(norm["dedupe_key"])
                    items.append(norm)

        hn = probe_hacker_news(qs[0], limit=4)
        sources_health["Hacker News"] = "OK" if hn.get("ok") else str(hn.get("error") or "ERROR")
        for it in hn.get("items") or []:
            norm = _normalize(it)
            if norm["dedupe_key"] not in seen:
                seen.add(norm["dedupe_key"])
                items.append(norm)

        ax = probe_arxiv(qs[0], limit=3)
        sources_health["arXiv"] = "OK" if ax.get("ok") else str(ax.get("error") or "ERROR")
        for it in ax.get("items") or []:
            norm = _normalize(it)
            if norm["dedupe_key"] not in seen:
                seen.add(norm["dedupe_key"])
                items.append(norm)

    # Explicitly mark social sources as not searched this run
    for blocked in ("X/Twitter", "Reddit", "YouTube", "Bluesky", "Product Hunt", "Google Trends"):
        sources_health.setdefault(blocked, "NOT_SEARCHED — needs API/permission")

    return {
        "ok": True,
        "queries": qs,
        "count": len(items),
        "items": items,
        "sources_health": sources_health,
        "coverage": source_coverage(),
    }
