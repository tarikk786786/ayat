"""plugins/jarvis_status.py — Jarvis-style machine + agent status spoken summary."""
from __future__ import annotations

PLUGIN = {
    "name": "jarvis_status",
    "description": (
        "Speak a short honest status of AYAT OS: agents presence, recent tasks, "
        "desktop/browser honesty, and voice ladder readiness. Use when Tarik asks "
        "system status, jarvis status, how's the ship, OS status, or what's running. "
        "Do NOT invent CONNECTED for MCP/WebView."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "detail": {
                "type": "STRING",
                "description": "optional: brief or full",
            },
        },
        "required": [],
    },
    "brief": "Jarvis OS status brief",
    "tier": "ops",
}


def run(parameters: dict, player=None, session_memory=None) -> str:
    detail = str((parameters or {}).get("detail") or "brief").strip().lower()
    parts: list[str] = []
    try:
        from core.orin_control_plane import agent_presence_board, list_recent_tasks
        agents = agent_presence_board()
        working = sum(1 for a in agents if str(a.get("status") or "") == "working")
        waiting = sum(1 for a in agents if str(a.get("status") or "") in ("waiting", "blocked"))
        parts.append(
            f"Organisation: {len(agents)} agents hain — {working} working aur {waiting} waiting."
        )
        tasks = list_recent_tasks(limit=5)
        if tasks:
            t0 = tasks[0]
            parts.append(f"Latest task: {t0.get('title')} ({t0.get('status')}).")
        else:
            parts.append("No recent organisation tasks.")
    except Exception as exc:
        parts.append(f"Agents unavailable ({type(exc).__name__}).")

    try:
        from core.desktop_browser import playwright_automation_status, webview2_status
        wv = webview2_status()
        pw = playwright_automation_status()
        parts.append(
            f"Browser UI: {wv.get('status', 'UNKNOWN')}; automation: {pw.get('status', 'UNKNOWN')}."
        )
    except Exception:
        parts.append("Desktop browser probes unavailable.")

    try:
        from core.voice_pipeline import voice_diagnostics
        d = voice_diagnostics()
        edge = (d.get("neural_tts") or {}).get("edge_tts") or {}
        fw = (d.get("stt_engines") or {}).get("faster_whisper") or {}
        parts.append(
            f"Voice: Edge TTS {'ready' if edge.get('installed') else 'install edge-tts'}; "
            f"Whisper {'installed' if fw.get('installed') else 'not installed'}."
        )
    except Exception:
        parts.append("Voice diagnostics unavailable.")

    if detail == "full":
        try:
            from core.plugin_catalog import list_plugin_catalog
            cat = list_plugin_catalog()
            parts.append(
                f"Plugins: {cat.get('enabled_count', 0)} enabled of {cat.get('valid_count', 0)} valid."
            )
        except Exception:
            pass

    text = "Tarik, AYAT status yeh hai — " + " ".join(parts)
    if player:
        try:
            player.write_log(f"AYAT: {text}")
        except Exception:
            pass
    return text
