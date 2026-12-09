"""core/migrations.py — Versioned SQLite Schema Migration Runner for AYAT (memory/ayat_os.db)."""
from __future__ import annotations

import sqlite3
import sys
import time
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from core.paths import data_dir

BASE_DIR = data_dir()

DB_PATH = BASE_DIR / "memory" / "ayat_os.db"

MIGRATIONS: list[tuple[int, str, list[str]]] = [
    (
        1,
        "0001_orin_tasks_and_audit",
        [
            """CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY, title TEXT NOT NULL, agent_id TEXT NOT NULL,
                status TEXT NOT NULL, autonomy_level INTEGER NOT NULL, created_at REAL NOT NULL, result TEXT
            )""",
            """CREATE TABLE IF NOT EXISTS audit_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL NOT NULL, agent_id TEXT NOT NULL,
                action TEXT NOT NULL, decision TEXT NOT NULL, detail TEXT
            )""",
        ],
    ),
    (
        2,
        "0002_music_studio",
        [
            """CREATE TABLE IF NOT EXISTS music_favorites (
                id INTEGER PRIMARY KEY AUTOINCREMENT, track_id TEXT UNIQUE, title TEXT,
                artist TEXT, source TEXT, stream_url TEXT, language TEXT, added_at TEXT
            )""",
            """CREATE TABLE IF NOT EXISTS music_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT, track_id TEXT, title TEXT,
                artist TEXT, source TEXT, played_at TEXT
            )""",
        ],
    ),
    (
        3,
        "0003_smart_home_and_marketplace",
        [
            """CREATE TABLE IF NOT EXISTS smarthome_devices (
                entity_id TEXT PRIMARY KEY, name TEXT, room TEXT, category TEXT, protocol TEXT,
                state TEXT, attributes_json TEXT, status TEXT, paired_at TEXT, updated_at TEXT
            )""",
            """CREATE TABLE IF NOT EXISTS smarthome_automations (
                id TEXT PRIMARY KEY, name TEXT, trigger_type TEXT, trigger_spec TEXT,
                action_spec TEXT, enabled INTEGER, approved INTEGER, created_at TEXT
            )""",
            """CREATE TABLE IF NOT EXISTS smarthome_audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, actor TEXT, entity_id TEXT,
                action TEXT, result TEXT, detail TEXT
            )""",
            """CREATE TABLE IF NOT EXISTS api_marketplace (
                api_id TEXT PRIMARY KEY, name TEXT, base_url TEXT UNIQUE, category TEXT, description TEXT,
                auth_type TEXT, pricing_tier TEXT, https_only INTEGER, cors TEXT, source_repo TEXT,
                license_notes TEXT, rate_limit TEXT, verified_status TEXT, favorite INTEGER DEFAULT 0, updated_at TEXT
            )""",
            """CREATE TABLE IF NOT EXISTS api_repo_sync (
                repo_id TEXT PRIMARY KEY, repo_url TEXT, last_synced TEXT, entries_count INTEGER, status TEXT
            )""",
        ],
    ),
    (
        4,
        "0004_capability_adapter_registry",
        [
            """CREATE TABLE IF NOT EXISTS capability_registry (
                cap_id TEXT PRIMARY KEY, name TEXT, repo_full_name TEXT, cap_type TEXT,
                install_method TEXT, dependencies_json TEXT, license TEXT, version TEXT,
                status TEXT, enabled INTEGER DEFAULT 1, adapter_path TEXT, previous_json TEXT,
                description TEXT, stars INTEGER DEFAULT 0, updated_at TEXT
            )""",
            """CREATE TABLE IF NOT EXISTS capability_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, cap_id TEXT, action TEXT, status TEXT, detail TEXT
            )""",
        ],
    ),
    (
        5,
        "0005_event_bus_and_workers",
        [
            """CREATE TABLE IF NOT EXISTS system_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, topic TEXT NOT NULL,
                source TEXT NOT NULL, payload_json TEXT NOT NULL
            )""",
        ],
    ),
    (
        6,
        "0006_perception_and_privacy",
        [
            """CREATE TABLE IF NOT EXISTS perception_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, modality TEXT NOT NULL,
                evidence_kind TEXT NOT NULL, speaker_id TEXT NOT NULL, confidence REAL NOT NULL,
                uncertainty TEXT NOT NULL, summary TEXT NOT NULL, payload_json TEXT
            )""",
            """CREATE TABLE IF NOT EXISTS speaker_profiles (
                speaker_id TEXT PRIMARY KEY, display_name TEXT NOT NULL,
                consent_granted INTEGER NOT NULL DEFAULT 0, enrolled_at TEXT NOT NULL
            )""",
        ],
    ),
    (
        7,
        "0007_universal_connectors",
        [
            """CREATE TABLE IF NOT EXISTS connectors (
                connector_id TEXT PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL,
                protocol TEXT NOT NULL, endpoint TEXT NOT NULL, auth_type TEXT NOT NULL,
                status TEXT NOT NULL, enabled INTEGER DEFAULT 1, quarantined INTEGER DEFAULT 0,
                version TEXT NOT NULL, previous_json TEXT, permissions_json TEXT,
                config_json TEXT, health_status TEXT, last_error TEXT, updated_at TEXT
            )""",
            """CREATE TABLE IF NOT EXISTS connector_tools (
                tool_id TEXT PRIMARY KEY, connector_id TEXT NOT NULL, name TEXT NOT NULL,
                description TEXT NOT NULL, input_schema_json TEXT, output_schema_json TEXT,
                required_scope TEXT NOT NULL, available INTEGER DEFAULT 1, version TEXT NOT NULL
            )""",
            """CREATE TABLE IF NOT EXISTS connector_secrets (
                connector_id TEXT NOT NULL, key_name TEXT NOT NULL,
                secret_obfuscated TEXT NOT NULL, updated_at TEXT NOT NULL,
                PRIMARY KEY (connector_id, key_name)
            )""",
            """CREATE TABLE IF NOT EXISTS connector_audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, connector_id TEXT NOT NULL,
                action TEXT NOT NULL, status TEXT NOT NULL, detail TEXT
            )""",
        ],
    ),
    (
        8,
        "0008_ayat_evolve",
        [
            """CREATE TABLE IF NOT EXISTS evolve_candidates (
                id TEXT PRIMARY KEY,
                dedupe_key TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                source TEXT NOT NULL,
                url TEXT NOT NULL DEFAULT '',
                description TEXT NOT NULL DEFAULT '',
                license TEXT NOT NULL DEFAULT '',
                version TEXT NOT NULL DEFAULT '',
                stars INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'discovered',
                score_total REAL NOT NULL DEFAULT 0,
                scores_json TEXT NOT NULL DEFAULT '{}',
                why_ayat TEXT NOT NULL DEFAULT '',
                ayat_module TEXT NOT NULL DEFAULT '',
                raw_json TEXT NOT NULL DEFAULT '{}',
                first_seen REAL NOT NULL,
                last_seen REAL NOT NULL,
                decision_note TEXT NOT NULL DEFAULT ''
            )""",
            """CREATE TABLE IF NOT EXISTS evolve_runs (
                id TEXT PRIMARY KEY,
                kind TEXT NOT NULL,
                started_at REAL NOT NULL,
                finished_at REAL NOT NULL DEFAULT 0,
                status TEXT NOT NULL,
                sources_json TEXT NOT NULL DEFAULT '{}',
                summary_json TEXT NOT NULL DEFAULT '{}',
                error TEXT NOT NULL DEFAULT ''
            )""",
            """CREATE TABLE IF NOT EXISTS evolve_capability_map (
                key TEXT PRIMARY KEY,
                area TEXT NOT NULL,
                module_path TEXT NOT NULL,
                status TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT '',
                updated_at REAL NOT NULL
            )""",
        ],
    ),
    (
        9,
        "0009_unified_events_and_permissions",
        [
            """CREATE TABLE IF NOT EXISTS unified_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id TEXT NOT NULL UNIQUE,
                ts TEXT NOT NULL,
                topic TEXT NOT NULL,
                component TEXT NOT NULL,
                action TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'ok',
                duration_ms REAL NOT NULL DEFAULT 0.0,
                provider TEXT NOT NULL DEFAULT '',
                task_id TEXT NOT NULL DEFAULT '',
                conversation_id TEXT NOT NULL DEFAULT '',
                approval_state TEXT NOT NULL DEFAULT 'none',
                error TEXT NOT NULL DEFAULT '',
                summary TEXT NOT NULL DEFAULT '',
                payload_json TEXT NOT NULL DEFAULT '{}'
            )""",
            """CREATE INDEX IF NOT EXISTS idx_unified_events_ts ON unified_events(id DESC)""",
            """CREATE INDEX IF NOT EXISTS idx_unified_events_comp ON unified_events(component, status)""",
            """CREATE TABLE IF NOT EXISTS permission_grants (
                capability TEXT PRIMARY KEY,
                state TEXT NOT NULL,
                scope TEXT NOT NULL,
                purpose TEXT NOT NULL DEFAULT '',
                requester TEXT NOT NULL DEFAULT 'system',
                updated_at TEXT NOT NULL
            )""",
            """CREATE TABLE IF NOT EXISTS permission_audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT NOT NULL,
                capability TEXT NOT NULL,
                action TEXT NOT NULL,
                state TEXT NOT NULL,
                actor TEXT NOT NULL DEFAULT 'system',
                detail TEXT NOT NULL DEFAULT ''
            )""",
        ],
    ),
    (
        10,
        "0010_semantic_memory_index",
        [
            """CREATE TABLE IF NOT EXISTS semantic_memories (
                id TEXT PRIMARY KEY,
                layer TEXT NOT NULL,
                text TEXT NOT NULL,
                tokens_json TEXT NOT NULL,
                source TEXT NOT NULL,
                sensitivity TEXT NOT NULL DEFAULT 'normal',
                encrypted INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL,
                expires_at REAL NOT NULL DEFAULT 0
            )""",
            """CREATE INDEX IF NOT EXISTS idx_semantic_layer ON semantic_memories(layer)""",
        ],
    ),
    (
        11,
        "autonomous_workflows persistent checkpoints and resource budgets",
        [
            """CREATE TABLE IF NOT EXISTS autonomous_workflows (
                id TEXT PRIMARY KEY,
                objective TEXT NOT NULL,
                mode TEXT NOT NULL DEFAULT 'supervised',
                priority INTEGER NOT NULL DEFAULT 5,
                status TEXT NOT NULL DEFAULT 'QUEUED',
                depends_on TEXT NOT NULL DEFAULT '',
                steps_json TEXT NOT NULL DEFAULT '[]',
                checkpoint_json TEXT NOT NULL DEFAULT '{}',
                current_step INTEGER NOT NULL DEFAULT 0,
                retries INTEGER NOT NULL DEFAULT 0,
                max_retries INTEGER NOT NULL DEFAULT 2,
                timeout_sec REAL NOT NULL DEFAULT 120.0,
                cost_budget_usd REAL NOT NULL DEFAULT 1.0,
                spent_usd REAL NOT NULL DEFAULT 0.0,
                orin_task_id TEXT NOT NULL DEFAULT '',
                error TEXT NOT NULL DEFAULT '',
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            )""",
            """CREATE INDEX IF NOT EXISTS idx_autonomy_status ON autonomous_workflows(status, priority)""",
        ],
    ),
]


def run_migrations(db_path: Path = DB_PATH) -> dict[str, Any]:
    """Apply pending schema migrations idempotently and return applied version metadata."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        "CREATE TABLE IF NOT EXISTS schema_migrations ("
        "version INTEGER PRIMARY KEY, name TEXT NOT NULL, applied_at TEXT NOT NULL)"
    )
    existing = {r[0] for r in conn.execute("SELECT version FROM schema_migrations").fetchall()}
    newly_applied: list[str] = []
    now = time.strftime("%Y-%m-%dT%H:%M:%S")

    for ver, name, stmts in MIGRATIONS:
        if ver in existing:
            continue
        for sql in stmts:
            conn.execute(sql)
        conn.execute("INSERT INTO schema_migrations (version, name, applied_at) VALUES (?,?,?)", (ver, name, now))
        newly_applied.append(name)

    conn.commit()
    rows = conn.execute("SELECT version, name, applied_at FROM schema_migrations ORDER BY version ASC").fetchall()
    conn.close()
    return {
        "ok": True,
        "db_path": str(db_path),
        "current_version": rows[-1][0] if rows else 0,
        "newly_applied": newly_applied,
        "migrations": [{"version": r[0], "name": r[1], "applied_at": r[2]} for r in rows],
    }


if __name__ == "__main__":
    print(run_migrations())
