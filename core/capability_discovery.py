"""core/capability_discovery.py — AYAT Multi-Source Universal Capability Discovery Engine.

Provides independent discovery adapters across:
- Local skills, actions & plugins
- GitHub repositories & MCP servers (uses GITHUB_TOKEN when present)
- Hugging Face models & spaces (uses HUGGINGFACE_TOKEN when present)
- npm registry search
- PyPI package lookup
- OpenAPI 3.x / Swagger 2.0 specification parser

Each adapter has its own timeout, error handling, and source attribution.
Never executes untrusted external code automatically.
Created by Tarik Islam.
"""
from __future__ import annotations

import json
import os
from typing import Any

import httpx


def _gh_headers() -> dict[str, str]:
    h = {"Accept": "application/vnd.github+json", "User-Agent": "AYAT-Discovery/1.0"}
    tok = os.getenv("GITHUB_TOKEN", "").strip()
    if tok:
        h["Authorization"] = f"Bearer {tok}"
    return h


def search_local(query: str) -> list[dict[str, Any]]:
    from core.skill_registry import list_builtin_actions, list_skills
    q = (query or "").strip().lower()
    out: list[dict[str, Any]] = []
    for s in list_skills():
        if not q or q in f"{s['name']} {s['category']} {s['purpose']}".lower():
            out.append({
                "name": s["name"],
                "source": "Local Skill",
                "type": "skill",
                "description": s["purpose"],
                "url": s["source"],
                "install": "Already installed",
                "status": s["status"],
            })
    for a in list_builtin_actions():
        if not q or q in a.lower():
            out.append({
                "name": a,
                "source": "Local Action",
                "type": "action",
                "description": f"Built-in core action ({a}.py)",
                "url": f"actions/{a}.py",
                "install": "Built-in",
                "status": "READY",
            })
    return out


def search_github(query: str, limit: int = 5, timeout: float = 8.0) -> dict[str, Any]:
    try:
        r = httpx.get(
            "https://api.github.com/search/repositories",
            params={"q": query, "sort": "stars", "per_page": limit},
            headers=_gh_headers(),
            timeout=timeout,
        )
        if r.status_code != 200:
            return {"ok": False, "source": "GitHub", "error": f"HTTP {r.status_code}", "items": []}
        items = []
        for repo in r.json().get("items") or []:
            items.append({
                "name": repo.get("full_name", ""),
                "source": "GitHub",
                "type": "repository",
                "description": (repo.get("description") or "")[:180],
                "url": repo.get("html_url", ""),
                "license": (repo.get("license") or {}).get("spdx_id") or "Check repo",
                "stars": repo.get("stargazers_count", 0),
                "install": f"git clone {repo.get('clone_url', '')}",
            })
        return {"ok": True, "source": "GitHub", "items": items}
    except Exception as e:
        return {"ok": False, "source": "GitHub", "error": str(e), "items": []}


def search_npm(query: str, limit: int = 5, timeout: float = 8.0) -> dict[str, Any]:
    try:
        r = httpx.get(
            "https://registry.npmjs.org/-/v1/search",
            params={"text": query, "size": limit},
            timeout=timeout,
        )
        if r.status_code != 200:
            return {"ok": False, "source": "npm", "error": f"HTTP {r.status_code}", "items": []}
        items = []
        for obj in r.json().get("objects") or []:
            pkg = obj.get("package") or {}
            items.append({
                "name": pkg.get("name", ""),
                "source": "npm",
                "type": "npm_package",
                "description": (pkg.get("description") or "")[:180],
                "url": (pkg.get("links") or {}).get("npm", ""),
                "version": pkg.get("version", ""),
                "install": f"npm install {pkg.get('name', '')}",
            })
        return {"ok": True, "source": "npm", "items": items}
    except Exception as e:
        return {"ok": False, "source": "npm", "error": str(e), "items": []}


def search_pypi_package(package_name: str, timeout: float = 6.0) -> dict[str, Any]:
    slug = (package_name or "").strip().lower().replace(" ", "-")
    if not slug:
        return {"ok": False, "source": "PyPI", "error": "Empty package name", "items": []}
    try:
        r = httpx.get(f"https://pypi.org/pypi/{slug}/json", timeout=timeout)
        if r.status_code != 200:
            return {"ok": False, "source": "PyPI", "error": f"HTTP {r.status_code}", "items": []}
        info = r.json().get("info") or {}
        return {
            "ok": True,
            "source": "PyPI",
            "items": [{
                "name": info.get("name", slug),
                "source": "PyPI",
                "type": "python_package",
                "description": (info.get("summary") or "")[:180],
                "url": info.get("package_url", f"https://pypi.org/project/{slug}/"),
                "version": info.get("version", ""),
                "license": info.get("license") or "See PyPI",
                "install": f"pip install {info.get('name', slug)}",
            }],
        }
    except Exception as e:
        return {"ok": False, "source": "PyPI", "error": str(e), "items": []}


def search_huggingface(query: str, limit: int = 5, timeout: float = 8.0) -> dict[str, Any]:
    headers = {}
    tok = os.getenv("HUGGINGFACE_TOKEN", "").strip()
    if tok:
        headers["Authorization"] = f"Bearer {tok}"
    try:
        r = httpx.get(
            "https://huggingface.co/api/models",
            params={"search": query, "limit": limit},
            headers=headers,
            timeout=timeout,
        )
        if r.status_code != 200:
            return {"ok": False, "source": "Hugging Face", "error": f"HTTP {r.status_code}", "items": []}
        items = []
        for m in r.json():
            mid = m.get("id", "")
            items.append({
                "name": mid,
                "source": "Hugging Face",
                "type": "hf_model",
                "description": f"Pipeline: {m.get('pipeline_tag') or 'general'} · Downloads: {m.get('downloads', 0)}",
                "url": f"https://huggingface.co/{mid}",
                "install": f"huggingface-cli download {mid}",
            })
        return {"ok": True, "source": "Hugging Face", "items": items}
    except Exception as e:
        return {"ok": False, "source": "Hugging Face", "error": str(e), "items": []}


def parse_openapi_spec(spec_or_url: str | dict[str, Any], timeout: float = 8.0) -> dict[str, Any]:
    """Parse an OpenAPI 3.x / Swagger 2.0 dict or URL and extract real endpoints."""
    try:
        if isinstance(spec_or_url, str):
            r = httpx.get(spec_or_url, timeout=timeout)
            if r.status_code != 200:
                return {"ok": False, "error": f"HTTP {r.status_code}"}
            spec = r.json()
        else:
            spec = spec_or_url
        info = spec.get("info") or {}
        paths = spec.get("paths") or {}
        endpoints = []
        for path, methods in list(paths.items())[:50]:
            if isinstance(methods, dict):
                for m, meta in methods.items():
                    if m.lower() in ("get", "post", "put", "patch", "delete"):
                        endpoints.append({
                            "method": m.upper(),
                            "path": path,
                            "summary": (meta.get("summary") or meta.get("operationId") or "") if isinstance(meta, dict) else "",
                        })
        return {
            "ok": True,
            "title": info.get("title", "Unknown API"),
            "version": info.get("version", ""),
            "endpoint_count": len(endpoints),
            "endpoints": endpoints,
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}


def discover_capabilities(query: str, include_remote: bool = True) -> dict[str, Any]:
    """Unified multi-source discovery across local and external registries."""
    results = search_local(query)
    sources_health = {"Local": "OK"}
    if include_remote and query.strip():
        for fn in (search_github, search_npm, search_huggingface):
            res = fn(query, limit=4)
            sources_health[res["source"]] = "OK" if res["ok"] else res.get("error", "ERROR")
            results.extend(res.get("items") or [])
        py_res = search_pypi_package(query)
        sources_health["PyPI"] = "OK" if py_res["ok"] else py_res.get("error", "NOT FOUND")
        results.extend(py_res.get("items") or [])

    return {
        "query": query,
        "count": len(results),
        "sources": sources_health,
        "results": results,
    }
