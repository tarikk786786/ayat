"""Evaluate discoveries against AYAT — popularity is not enough."""
from __future__ import annotations

import re
from typing import Any

from core.evolve.capability_map import existing_module_hints

# Licence hard-fail patterns (companion/AI emotional apps often blocked).
_BAD_LICENSE_MARKERS = (
    "indic open model",
    "prohibited",
    "no commercial",
    "non-commercial only",
    "commons clause",
)

_AYAT_KEYWORDS = {
    "voice": ("voice", "tts", "stt", "whisper", "speech", "asr", "vad", "wake"),
    "emotion": ("emotion", "sentiment", "prosody"),
    "agent": ("agent", "mcp", "orchestr", "langgraph", "crewai", "autogen"),
    "memory": ("memory", "vector", "rag", "graphiti", "mem0"),
    "security": ("security", "snyk", "scan", "sandbox", "permission"),
    "ui": ("react", "three", "r3f", "avatar", "animation", "ui"),
    "performance": ("performance", "optimize", "low-ram", "quantiz", "gguf"),
    "research": ("research", "arxiv", "benchmark", "eval"),
}

_MODULE_HINTS = {
    "voice": "core/human_voice/",
    "emotion": "core/emotion_engine.py",
    "agent": "core/orin_control_plane.py",
    "memory": "core/ayat_store.py",
    "security": "core/secretstore.py",
    "ui": "dashboard/web/src/",
    "performance": "core/audio_intelligence.py",
    "research": "core/tasks/research.py",
}


def _text_blob(item: dict[str, Any]) -> str:
    return " ".join(
        str(item.get(k) or "")
        for k in ("name", "description", "type", "source", "license", "category")
    ).lower()


def _detect_category(item: dict[str, Any]) -> str:
    blob = _text_blob(item)
    for cat, words in _AYAT_KEYWORDS.items():
        if any(w in blob for w in words):
            return cat
    t = str(item.get("type") or "").lower()
    if "hf_model" in t or "model" in t:
        return "agent"
    if "repository" in t:
        return "research"
    return "general"


def score_discovery(item: dict[str, Any], *, known_modules: list[str] | None = None) -> dict[str, Any]:
    """Return weighted scores, decision threshold, and why-Ayat explanation.

    Does not claim sandbox benchmarks were run — Phase 1 is heuristic + evidence fields only.
    """
    known = known_modules if known_modules is not None else existing_module_hints()
    blob = _text_blob(item)
    category = item.get("category") or _detect_category(item)
    stars = int(item.get("stars") or 0)
    license_txt = str(item.get("license") or "").lower()

    hard_fail = None
    if any(m in license_txt or m in blob for m in _BAD_LICENSE_MARKERS):
        hard_fail = "Licence appears incompatible with AYAT companion use"
    if "bodhan" in blob and "indic" in blob:
        hard_fail = "Indic Open Model Licence excludes companion/emotional-dependency apps"

    # Improvement (25): keyword fit vs empty fluff
    improve = 8.0
    for words in _AYAT_KEYWORDS.values():
        if any(w in blob for w in words):
            improve += 3.0
    improve = min(25.0, improve)

    # Compatibility (20)
    compat = 10.0
    if item.get("source") in ("GitHub", "PyPI", "npm", "Hugging Face", "Local Skill", "Local Action"):
        compat += 4.0
    if "python" in blob or item.get("source") in ("PyPI", "GitHub", "Local Skill", "Local Action"):
        compat += 3.0
    if "typescript" in blob or "react" in blob:
        compat += 2.0  # web OS path exists
    # Duplicate penalty
    module = _MODULE_HINTS.get(category, "")
    duplicate = any(module and module in m for m in known)
    if duplicate and category in ("voice", "emotion", "memory"):
        compat -= 8.0
        improve -= 6.0
    compat = max(0.0, min(20.0, compat))
    improve = max(0.0, min(25.0, improve))

    # Reliability (15) — stars / known source
    reliability = 5.0
    if stars >= 5000:
        reliability += 8.0
    elif stars >= 500:
        reliability += 6.0
    elif stars >= 50:
        reliability += 4.0
    elif item.get("source") in ("Local Skill", "Local Action"):
        reliability += 7.0
    reliability = min(15.0, reliability)

    # Resources (15) — prefer small / local wording; penalize huge stacks
    resources = 10.0
    if any(w in blob for w in ("lightweight", "edge", "gguf", "onnx", "cpu", "small")):
        resources += 4.0
    if any(w in blob for w in ("70b", "405b", "multi-gpu", "enterprise cluster")):
        resources -= 8.0
    if any(w in blob for w in ("docker", "kubernetes", "temporal")):
        resources -= 2.0
    resources = max(0.0, min(15.0, resources))

    # Security (15) — Phase 1: no scanner yet; withhold points + note
    security = 8.0
    if "sandbox" in blob or "permission" in blob:
        security += 3.0
    if hard_fail:
        security = 0.0
    security = min(15.0, security)

    # Licence (10)
    licence_score = 6.0
    if any(x in license_txt for x in ("mit", "apache", "bsd", "mpl")):
        licence_score = 10.0
    elif license_txt in ("", "check repo", "see pypi", "unknown"):
        licence_score = 4.0
    if hard_fail:
        licence_score = 0.0

    total = round(improve + compat + reliability + resources + security + licence_score, 1)
    if hard_fail:
        decision = "reject"
        status = "rejected"
    elif total >= 85:
        decision = "strong_candidate"
        status = "shortlisted"
    elif total >= 70:
        decision = "sandbox_experiment"
        status = "shortlisted"
    elif total >= 50:
        decision = "keep_researching"
        status = "researching"
    else:
        decision = "reject"
        status = "rejected"

    why = (
        f"Category={category}. Score {total}/100 "
        f"(improve {improve:.0f}, compat {compat:.0f}, maturity {reliability:.0f}, "
        f"resources {resources:.0f}, security {security:.0f}, licence {licence_score:.0f}). "
    )
    if duplicate:
        why += "Overlaps an existing AYAT module — prefer adapter/upgrade over duplicate system. "
    if hard_fail:
        why += f"HARD FAIL: {hard_fail}. "
    why += "Phase 1: no sandbox benchmark yet — do not treat score as measured runtime proof."

    return {
        "category": category,
        "ayat_module": module or "unmapped",
        "scores": {
            "improvement": round(improve, 1),
            "compatibility": round(compat, 1),
            "reliability": round(reliability, 1),
            "resources": round(resources, 1),
            "security": round(security, 1),
            "licence": round(licence_score, 1),
        },
        "score_total": total,
        "decision": decision,
        "status": status,
        "why_ayat": why,
        "hard_fail": hard_fail,
        "duplicate_risk": bool(duplicate),
        "benchmarked": False,
    }
