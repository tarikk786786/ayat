"""Machine-readable map of what AYAT already has — prevents duplicate recommendations."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from core.evolve.store import list_capability_map, upsert_capability
from core.paths import data_dir

ROOT = data_dir()

# Static inventory of known modules. Status is verified against filesystem.
_SEED: tuple[tuple[str, str, str, str], ...] = (
    ("brain_orchestrator", "brain", "core/brain_orchestrator.py", "Model routing, cooldowns, tool permission gate"),
    ("conversation_engine", "brain", "core/conversation_engine.py", "Web/OS conversation turns"),
    ("orin_control_plane", "control", "core/orin_control_plane.py", "ORIN + specialists + TaskEngine dispatch"),
    ("task_engine", "control", "core/tasks/engine.py", "Background research/coding tasks"),
    ("task_research", "research", "core/tasks/research.py", "Staged deep research with citation checks"),
    ("capability_discovery", "research", "core/capability_discovery.py", "GitHub/HF/npm/PyPI/local discovery"),
    ("capability_adapter", "research", "core/capability_adapter.py", "Capability registry adapt/toggle/rollback"),
    ("skill_registry", "capabilities", "core/skill_registry.py", "Local skills inventory + smoke tests"),
    ("ayat_store", "memory", "core/ayat_store.py", "Conversations, MCP catalogue, automations"),
    ("event_bus", "control", "core/event_bus.py", "Internal events + system_events table"),
    ("human_voice", "voice", "core/human_voice/", "Voice intelligence façade + specialists"),
    ("voice_pipeline", "voice", "core/voice_pipeline.py", "STT/TTS ladder for dashboard"),
    ("emotion_engine", "voice", "core/emotion_engine.py", "Text emotion cues + response plans"),
    ("wake_word", "voice", "core/wake_word.py", "openWakeWord desktop wake"),
    ("visual_experience", "ui", "dashboard/web/src/visual/", "VXE particle core + quality tiers"),
    ("dashboard_os", "ui", "dashboard/web/src/", "React 3D OS"),
)


def refresh_capability_map() -> list[dict[str, Any]]:
    for key, area, rel, notes in _SEED:
        path = ROOT / rel
        exists = path.exists()
        status = "present" if exists else "missing"
        upsert_capability(key, area, rel, status, notes=notes)
    return list_capability_map()


def existing_module_hints() -> list[str]:
    rows = list_capability_map() or refresh_capability_map()
    return [f"{r['key']}:{r['module_path']}" for r in rows if r.get("status") == "present"]
