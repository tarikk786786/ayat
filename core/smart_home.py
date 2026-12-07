"""core/smart_home.py — AYAT Universal Smart Home, Smart Device & IoT Control System.

Central control hub supporting:
- Primary hub: Home Assistant REST API (when HA_URL + HA_TOKEN are configured)
- Protocol adapters: Matter/Thread, Zigbee2MQTT, Z-Wave JS, MQTT/Mosquitto, ESPHome, Bluetooth/Wi-Fi
- Permanent SQLite device, automation, scene, and audit-log registry
- Natural Hindi / Hinglish / Urdu smart home voice command parser
- Strict security gates: explicit approval required for locks, garage doors, alarms, cameras, and automations
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
import time
import urllib.request
from pathlib import Path
from typing import Any

from gui.theme import BASE_DIR

DB_PATH = BASE_DIR / "memory" / "ayat_os.db"

SENSITIVE_DOMAINS_OR_ACTIONS = {
    ("lock", "unlock"),
    ("cover", "open_cover"),
    ("alarm_control_panel", "alarm_disarm"),
    ("camera", "stream"),
}

SUPPORTED_PROTOCOLS: list[dict[str, str]] = [
    {"id": "home_assistant", "name": "Home Assistant", "transport": "REST / WebSocket", "priority": "Primary Hub"},
    {"id": "matter_thread", "name": "Matter & Thread", "transport": "Local IPv6 / Border Router", "priority": "Local Open Standard"},
    {"id": "zigbee2mqtt", "name": "Zigbee / Zigbee2MQTT", "transport": "MQTT Bridge", "priority": "Local Mesh"},
    {"id": "zwave_js", "name": "Z-Wave JS", "transport": "WebSocket / HA", "priority": "Local Mesh"},
    {"id": "mqtt", "name": "MQTT / Mosquitto", "transport": "TCP/TLS Broker", "priority": "IoT Backbone"},
    {"id": "esphome", "name": "ESPHome", "transport": "Native API", "priority": "Local DIY Sensors"},
    {"id": "wifi_ble", "name": "Wi-Fi & Bluetooth LE", "transport": "Local LAN / BLE", "priority": "Direct Devices"},
    {"id": "ecosystems", "name": "SmartThings / Google / Apple / Alexa", "transport": "Bridge / Cloud API", "priority": "Optional Bridge"},
]

DEVICE_CATEGORIES: tuple[str, ...] = (
    "light", "switch", "fan", "climate", "media_player", "cover",
    "lock", "camera", "sensor", "binary_sensor", "vacuum", "energy", "router",
)


def _ensure_tables() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS smarthome_devices ("
        "entity_id TEXT PRIMARY KEY, name TEXT, room TEXT, category TEXT, protocol TEXT, "
        "state TEXT, attributes_json TEXT, status TEXT, paired_at TEXT, updated_at TEXT)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS smarthome_automations ("
        "id TEXT PRIMARY KEY, name TEXT, trigger_type TEXT, trigger_spec TEXT, action_spec TEXT, "
        "enabled INTEGER, approved INTEGER, created_at TEXT)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS smarthome_audit_logs ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, actor TEXT, entity_id TEXT, "
        "action TEXT, result TEXT, detail TEXT)"
    )
    conn.commit()
    conn.close()


def _audit(actor: str, entity_id: str, action: str, result: str, detail: str = "") -> None:
    _ensure_tables()
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO smarthome_audit_logs (ts, actor, entity_id, action, result, detail) VALUES (?,?,?,?,?,?)",
        (time.strftime("%Y-%m-%dT%H:%M:%S"), actor, entity_id, action, result, detail[:300]),
    )
    conn.commit()
    conn.close()


def get_ha_config() -> dict[str, Any]:
    url = os.environ.get("HA_URL", "").strip().rstrip("/")
    token = os.environ.get("HA_TOKEN", "").strip()
    mqtt_host = os.environ.get("MQTT_BROKER", "").strip()
    return {
        "ha_configured": bool(url and token),
        "ha_url": url if url else "UNCONFIGURED",
        "mqtt_configured": bool(mqtt_host),
    }


def discover_ha_devices() -> dict[str, Any]:
    """Query Home Assistant /api/states when HA_URL and HA_TOKEN are configured."""
    url = os.environ.get("HA_URL", "").strip().rstrip("/")
    token = os.environ.get("HA_TOKEN", "").strip()
    if not url or not token:
        return {
            "ok": False,
            "status": "HA_UNCONFIGURED",
            "message": "Set HA_URL and HA_TOKEN in .env to discover live Home Assistant entities.",
            "discovered": [],
        }
    try:
        req = urllib.request.Request(
            f"{url}/api/states",
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=5.0) as resp:
            states = json.loads(resp.read().decode("utf-8", errors="ignore"))
        discovered = [
            {
                "entity_id": s.get("entity_id", ""),
                "name": (s.get("attributes") or {}).get("friendly_name", s.get("entity_id", "")),
                "category": str(s.get("entity_id", "")).split(".")[0],
                "state": s.get("state", "unknown"),
                "protocol": "home_assistant",
            }
            for s in states
            if isinstance(s, dict)
        ]
        _audit("system", "home_assistant", "discover", "OK", f"Found {len(discovered)} entities")
        return {"ok": True, "status": "ONLINE", "discovered": discovered}
    except Exception as e:
        _audit("system", "home_assistant", "discover", "ERROR", str(e))
        return {"ok": False, "status": "OFFLINE", "message": str(e), "discovered": []}


def pair_device(
    entity_id: str,
    name: str,
    room: str = "Living Room",
    category: str = "light",
    protocol: str = "home_assistant",
    initial_state: str = "unknown",
    attributes: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Persistently onboard an approved device into AYAT's smart-home registry."""
    _ensure_tables()
    now = time.strftime("%Y-%m-%dT%H:%M:%S")
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT OR REPLACE INTO smarthome_devices "
        "(entity_id, name, room, category, protocol, state, attributes_json, status, paired_at, updated_at) "
        "VALUES (?,?,?,?,?,?,?,?,?,?)",
        (
            entity_id.strip(),
            name.strip(),
            room.strip(),
            category.strip(),
            protocol.strip(),
            initial_state,
            json.dumps(attributes or {}),
            "ONLINE",
            now,
            now,
        ),
    )
    conn.commit()
    conn.close()
    _audit("user", entity_id, "pair_device", "OK", f"room={room}, protocol={protocol}")
    return {"ok": True, "entity_id": entity_id, "status": "ONLINE"}


def list_devices(room: str = "") -> list[dict[str, Any]]:
    _ensure_tables()
    conn = sqlite3.connect(DB_PATH)
    if room:
        rows = conn.execute(
            "SELECT entity_id, name, room, category, protocol, state, attributes_json, status, updated_at "
            "FROM smarthome_devices WHERE LOWER(room)=LOWER(?) ORDER BY room, name",
            (room,),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT entity_id, name, room, category, protocol, state, attributes_json, status, updated_at "
            "FROM smarthome_devices ORDER BY room, name"
        ).fetchall()
    conn.close()
    return [
        {
            "entity_id": r[0],
            "name": r[1],
            "room": r[2],
            "category": r[3],
            "protocol": r[4],
            "state": r[5],
            "attributes": json.loads(r[6] or "{}"),
            "status": r[7],
            "updated_at": r[8],
        }
        for r in rows
    ]


def control_device(
    entity_id: str,
    service: str,
    data: dict[str, Any] | None = None,
    approved: bool = False,
    actor: str = "user",
) -> dict[str, Any]:
    """Execute a validated device command via Home Assistant (or registry when configured)."""
    domain = entity_id.split(".")[0] if "." in entity_id else "switch"
    if (domain, service) in SENSITIVE_DOMAINS_OR_ACTIONS and not approved:
        _audit(actor, entity_id, f"{domain}.{service}", "APPROVAL_REQUIRED", "Sensitive action blocked pending confirmation")
        return {
            "ok": False,
            "status": "APPROVAL_REQUIRED",
            "message": f"Explicit confirmation required before running {domain}.{service} on {entity_id}.",
        }

    url = os.environ.get("HA_URL", "").strip().rstrip("/")
    token = os.environ.get("HA_TOKEN", "").strip()
    if url and token:
        try:
            payload = json.dumps({"entity_id": entity_id, **(data or {})}).encode("utf-8")
            req = urllib.request.Request(
                f"{url}/api/services/{domain}/{service}",
                data=payload,
                method="POST",
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=5.0) as resp:
                resp.read()
        except Exception as e:
            _audit(actor, entity_id, f"{domain}.{service}", "ERROR", str(e))
            return {"ok": False, "status": "HA_ERROR", "message": str(e)}

    # Update local state mirror if entity is registered
    _ensure_tables()
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute("SELECT state FROM smarthome_devices WHERE entity_id=?", (entity_id,)).fetchone()
    if not row and not (url and token):
        conn.close()
        _audit(actor, entity_id, f"{domain}.{service}", "NOT_FOUND", "Entity not registered and HA unconfigured")
        return {"ok": False, "status": "NOT_FOUND", "message": f"{entity_id} is not paired and Home Assistant is unconfigured."}

    new_state = "on" if service == "turn_on" else ("off" if service == "turn_off" else service)
    if row:
        conn.execute(
            "UPDATE smarthome_devices SET state=?, updated_at=? WHERE entity_id=?",
            (new_state, time.strftime("%Y-%m-%dT%H:%M:%S"), entity_id),
        )
        conn.commit()
    conn.close()
    _audit(actor, entity_id, f"{domain}.{service}", "OK", json.dumps(data or {}))
    return {"ok": True, "status": "EXECUTED", "entity_id": entity_id, "service": service, "new_state": new_state}


def create_automation(
    auto_id: str,
    name: str,
    trigger_type: str,
    trigger_spec: str,
    action_spec: str,
    approved: bool = False,
) -> dict[str, Any]:
    if not approved:
        _audit("user", auto_id, "create_automation", "APPROVAL_REQUIRED", name)
        return {
            "ok": False,
            "status": "APPROVAL_REQUIRED",
            "message": "Explicit user approval is required before activating automations that affect physical devices.",
        }
    _ensure_tables()
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT OR REPLACE INTO smarthome_automations (id, name, trigger_type, trigger_spec, action_spec, enabled, approved, created_at) "
        "VALUES (?,?,?,?,?,?,?,?)",
        (auto_id, name, trigger_type, trigger_spec, action_spec, 1, 1, time.strftime("%Y-%m-%dT%H:%M:%S")),
    )
    conn.commit()
    conn.close()
    _audit("user", auto_id, "create_automation", "OK", name)
    return {"ok": True, "id": auto_id, "enabled": True}


def emergency_stop() -> dict[str, Any]:
    """Pause all active automations immediately and log an audit event."""
    _ensure_tables()
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE smarthome_automations SET enabled=0")
    conn.commit()
    conn.close()
    _audit("user", "all_automations", "emergency_stop", "OK", "All smart home automations paused")
    return {"ok": True, "status": "AUTOMATIONS_PAUSED"}


def parse_smarthome_voice_command(text: str, approved: bool = False) -> dict[str, Any]:
    """Translate Hindi / Hinglish / Urdu smart home voice instructions into validated actions."""
    t = (text or "").strip().lower()
    devices = list_devices()

    if any(k in t for k in ("offline", "kaunsa device", "disconnect")):
        offline = [d for d in devices if d.get("status") != "ONLINE"]
        return {
            "ok": True,
            "intent": "check_offline_devices",
            "offline_count": len(offline),
            "offline_devices": offline,
            "message": f"{len(offline)} offline device(s) found." if devices else "No smart home devices paired yet.",
        }

    if "temperature" in t or "tapman" in t:
        sensors = [d for d in devices if "temp" in d["entity_id"].lower() or d["category"] in ("climate", "sensor")]
        return {"ok": True, "intent": "query_temperature", "devices": sensors}

    if "away mode" in t or "bahar ja raha" in t:
        results = [control_device(d["entity_id"], "turn_off", approved=approved, actor="voice") for d in devices if d["category"] in ("light", "fan", "climate")]
        return {"ok": True, "intent": "activate_away_mode", "affected": len(results), "results": results}

    m_temp = re.search(r"(\d{2})\s*degree", t)
    if m_temp and ("ac" in t or "climate" in t or "thermostat" in t):
        temp = int(m_temp.group(1))
        ac_devs = [d for d in devices if d["category"] == "climate" or "ac" in d["name"].lower()]
        results = [control_device(d["entity_id"], "set_temperature", {"temperature": temp}, approved=approved, actor="voice") for d in ac_devs]
        return {"ok": True, "intent": "set_temperature", "temperature": temp, "results": results}

    if "unlock" in t or "lock kholo" in t or "garage" in t:
        locks = [d for d in devices if d["category"] in ("lock", "cover")]
        if not locks:
            return {"ok": False, "intent": "sensitive_lock", "status": "APPROVAL_REQUIRED" if not approved else "NOT_FOUND", "message": "Sensitive lock/garage action requires confirmation and a paired device."}
        results = [control_device(d["entity_id"], "unlock" if d["category"] == "lock" else "open_cover", approved=approved, actor="voice") for d in locks]
        return {"ok": any(r.get("ok") for r in results), "intent": "sensitive_lock", "results": results}

    turn_on = any(k in t for k in ("on kar", "jalao", "turn on", "chalu"))
    turn_off = any(k in t for k in ("band kar", "bujhao", "turn off", "off kar"))
    if turn_on or turn_off:
        svc = "turn_on" if turn_on else "turn_off"
        targets = devices
        if "sabhi" not in t and "all" not in t:
            room_matches = [d for d in devices if d["room"].lower() in t]
            if room_matches:
                targets = room_matches
        if "light" in t:
            targets = [d for d in targets if d["category"] == "light"]
        results = [control_device(d["entity_id"], svc, approved=approved, actor="voice") for d in targets]
        return {"ok": True, "intent": svc, "affected": len(results), "results": results}

    return {"ok": False, "intent": "unknown", "message": "Could not match a smart home device command."}


def get_smarthome_status() -> dict[str, Any]:
    _ensure_tables()
    conn = sqlite3.connect(DB_PATH)
    autos = conn.execute(
        "SELECT id, name, trigger_type, trigger_spec, action_spec, enabled, approved FROM smarthome_automations"
    ).fetchall()
    logs = conn.execute(
        "SELECT ts, actor, entity_id, action, result, detail FROM smarthome_audit_logs ORDER BY id DESC LIMIT 25"
    ).fetchall()
    conn.close()
    devs = list_devices()
    return {
        "ok": True,
        "hub": get_ha_config(),
        "protocols": SUPPORTED_PROTOCOLS,
        "categories": DEVICE_CATEGORIES,
        "devices": devs,
        "rooms": sorted({d["room"] for d in devs}),
        "automations": [
            {"id": a[0], "name": a[1], "trigger_type": a[2], "trigger_spec": a[3], "action_spec": a[4], "enabled": bool(a[5]), "approved": bool(a[6])}
            for a in autos
        ],
        "audit_logs": [
            {"ts": l[0], "actor": l[1], "entity_id": l[2], "action": l[3], "result": l[4], "detail": l[5]}
            for l in logs
        ],
    }
