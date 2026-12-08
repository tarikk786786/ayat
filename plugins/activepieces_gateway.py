"""Voice/tool plugin — Activepieces integrations gateway status and approved invoke."""

PLUGIN = {
    "name": "activepieces_gateway",
    "description": (
        "Check AYAT's Activepieces integrations gateway status, list curated pieces "
        "(WhatsApp, Gmail, Slack, GitHub, Notion, Telegram, …), or request an approved "
        "webhook invoke. Prefer this over inventing per-app tools. "
        "Do NOT use for local file or system actions."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {
                "type": "STRING",
                "description": "status | pieces | invoke | approvals",
            },
            "piece_id": {
                "type": "STRING",
                "description": "Curated piece id for invoke (e. of gmail, slack, github)",
            },
            "integration_action": {
                "type": "STRING",
                "description": "Action name to send through the Activepieces flow webhook",
            },
            "webhook_url": {
                "type": "STRING",
                "description": "Activepieces catch-webhook URL (required for invoke)",
            },
            "payload_json": {
                "type": "STRING",
                "description": "Optional JSON object string for invoke payload",
            },
        },
        "required": ["action"],
    },
}


def run(parameters: dict, player=None, session_memory=None) -> str:
    action = str((parameters or {}).get("action") or "status").strip().lower()
    try:
        from core.integrations import gateway
    except Exception as e:
        return f"Integrations gateway is unavailable: {e}"

    try:
        if action in ("status", "probe"):
            snap = gateway.probe_and_sync()
            if player:
                try:
                    player.write_log(f"AYAT: Activepieces status {snap.get('status')}")
                except Exception:
                    pass
            return (
                f"Activepieces gateway is {snap.get('status')}. "
                f"Base URL {snap.get('base_url')}. "
                f"{snap.get('honesty', '')}"
            )

        if action in ("pieces", "list", "catalog"):
            dash = gateway.dashboard_snapshot()
            lines = []
            for p in dash.get("pieces") or []:
                lines.append(f"{p['display_name']}: {p.get('connection_status')}")
            if not lines:
                return "No curated pieces available. Enable the gateway and set Activepieces URL."
            return "Integrations — " + "; ".join(lines)

        if action in ("approvals", "pending"):
            pending = gateway.list_pending_approvals()
            if not pending:
                return "No pending integration approvals."
            bits = [f"{r.get('id')} {r.get('piece_id')}/{r.get('action')}" for r in pending[:8]]
            return "Pending approvals: " + "; ".join(bits)

        if action == "invoke":
            import json

            piece_id = str(parameters.get("piece_id") or "").strip()
            integ_action = str(parameters.get("integration_action") or parameters.get("tool") or "").strip()
            webhook_url = str(parameters.get("webhook_url") or "").strip()
            raw = str(parameters.get("payload_json") or "").strip()
            payload = {}
            if raw:
                try:
                    payload = json.loads(raw)
                except Exception:
                    return "payload_json must be valid JSON."
            if not piece_id or not integ_action:
                return "invoke needs piece_id and integration_action."
            result = gateway.invoke_integration(
                piece_id,
                integ_action,
                payload,
                webhook_url=webhook_url,
                approved=False,
            )
            if result.get("status") == "WAITING_APPROVAL":
                return (
                    f"That {piece_id} action needs your approval "
                    f"(id {result.get('approval_id')}). Approve it in the Integrations dashboard."
                )
            if result.get("ok"):
                return f"Dispatched {piece_id}/{integ_action} to Activepieces."
            return f"Invoke failed: {result.get('error') or result.get('hint') or 'unknown error'}"

        return "Unknown action. Use status, pieces, approvals, or invoke."
    except Exception as e:
        return f"Activepieces gateway error: {e}"
