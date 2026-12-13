"""core/evolve/reporting.py — Weekly continuous research report & license/fit summary."""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from core.evolve.store import list_candidates
from core.migrations import DB_PATH


def _pricing_status(item: dict[str, Any]) -> str:
    src = str(item.get("source") or "").lower()
    desc = str(item.get("description") or "").lower()
    if any(k in desc for k in ("paid", "enterprise", "api key required", "subscription")):
        return "paid_or_api_key"
    if src in ("github", "pypi", "npm", "huggingface", "hugging face", "arxiv", "hacker news", "local skill", "local action"):
        return "free_open_source"
    return "unknown"


def _hardware_note(category: str, item: dict[str, Any]) -> str:
    blob = f"{category} {item.get('description') or ''}".lower()
    if any(w in blob for w in ("cuda", "gpu", "gguf", "70b", "vllm", "whisper-large")):
        return "GPU recommended for heavy local inference; CPU fallback slower"
    return "Lightweight CPU / modest RAM compatible"


def generate_weekly_research_report(
    *,
    candidates: list[dict[str, Any]] | None = None,
    limit: int = 20,
    db_path: Path = DB_PATH,
) -> dict[str, Any]:
    """Build structured JSON + Markdown weekly research digest from discovered candidates.

    Never executes or installs discovered code automatically.
    """
    rows = candidates if candidates is not None else list_candidates(limit=limit, db_path=db_path)
    entries: list[dict[str, Any]] = []
    by_category: dict[str, int] = {}

    for row in rows[:limit]:
        cat = str(row.get("category") or "general")
        by_category[cat] = by_category.get(cat, 0) + 1
        score = float(row.get("score_total") or 0.0)
        status = str(row.get("status") or "discovered")
        phase = (
            "reject_license_or_risk"
            if status == "rejected"
            else ("suggest_sandbox_eval" if score >= 65.0 else "watch_and_defer")
        )
        entries.append({
            "name": str(row.get("name") or ""),
            "category": cat,
            "source": str(row.get("source") or ""),
            "url": str(row.get("url") or ""),
            "license": str(row.get("license") or "unspecified"),
            "pricing": _pricing_status(row),
            "hardware": _hardware_note(cat, row),
            "score_total": round(score, 1),
            "status": status,
            "recommended_phase": phase,
            "why_ayat": str(row.get("why_ayat") or ""),
            "existing_overlap": str(row.get("ayat_module") or ""),
        })

    lines = [
        f"# AYAT Continuous Research Digest ({time.strftime('%Y-%m-%d')})",
        "",
        f"- Total evaluated candidates: {len(entries)}",
        f"- Categories: {', '.join(f'{k}={v}' for k, v in sorted(by_category.items())) or 'none'}",
        "- Auto-install policy: **DISABLED** (suggest / sandbox evaluation only)",
        "",
        "| Candidate | Category | Source | License | Pricing | Score | Phase |",
        "|---|---|---|---|---|---:|---|",
    ]
    for e in entries:
        link = f"[{e['name']}]({e['url']})" if e["url"] else e["name"]
        lines.append(
            f"| {link} | {e['category']} | {e['source']} | {e['license']} | {e['pricing']} | {e['score_total']} | {e['recommended_phase']} |"
        )

    return {
        "ok": True,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "auto_install": False,
        "category_counts": by_category,
        "entries": entries,
        "markdown": "\n".join(lines),
    }


def write_weekly_research_report(
    *,
    output_dir: Path | None = None,
    candidates: list[dict[str, Any]] | None = None,
    limit: int = 20,
    db_path: Path = DB_PATH,
) -> dict[str, Any]:
    """Persist weekly research Markdown digest under reports/ (never auto-installs code)."""
    from core.paths import data_dir

    report = generate_weekly_research_report(candidates=candidates, limit=limit, db_path=db_path)
    out_dir = Path(output_dir) if output_dir is not None else (data_dir() / "reports")
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y-%m-%d")
    out_path = out_dir / f"{stamp}-weekly-research-digest.md"
    out_path.write_text(report["markdown"] + "\n", encoding="utf-8")
    return {**report, "path": str(out_path)}
