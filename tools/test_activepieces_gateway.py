"""Activepieces integrations gateway — honesty, approvals, catalog."""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_catalog_covers_requested_apps():
    from core.integrations.catalog import CURATED_PIECES, is_sensitive_tool, piece_by_id

    ids = {p["id"] for p in CURATED_PIECES}
    for needed in ("whatsapp", "gmail", "telegram", "github", "slack", "notion"):
        assert needed in ids, needed
    assert piece_by_id("gmail")["sensitive"] is True
    assert is_sensitive_tool("send_message", "slack") is True
    assert is_sensitive_tool("list_rows", "google_sheets") is False


def test_status_classifier_never_returns_connected_from_health():
    from core.integrations.mcp_bridge import classify_status

    assert classify_status(enabled=False, health_ok=True, oauth_ok=True) == "DISABLED"
    assert classify_status(enabled=True, health_ok=False, oauth_ok=False) == "UNREACHABLE"
    assert classify_status(enabled=True, health_ok=True, oauth_ok=False) == "REGISTERED"
    assert classify_status(enabled=True, health_ok=True, oauth_ok=True) == "REACHABLE"
    for status in (
        classify_status(enabled=True, health_ok=True, oauth_ok=True),
        classify_status(enabled=True, health_ok=True, oauth_ok=False),
    ):
        assert status != "CONNECTED"


def test_disabled_gateway_snapshot_is_honest():
    from core.integrations import config, gateway

    fixed_public = {
        "enabled": False,
        "base_url": "http://127.0.0.1:9",
        "mcp_path": "/mcp/platform",
        "mcp_url": "http://127.0.0.1:9/mcp/platform",
        "project_id": "",
        "has_api_key": False,
        "has_webhook_secret": False,
        "allowed_pieces": [],
        "connect_ui_url": "http://127.0.0.1:9/connections",
        "credentials_storage": "activepieces_encrypted_connections",
        "ayat_holds_oauth_tokens": False,
    }
    with mock.patch.object(
        config,
        "get_settings",
        return_value={**config.DEFAULTS, "enabled": False, "base_url": "http://127.0.0.1:9"},
    ):
        with mock.patch.object(config, "public_settings", return_value=fixed_public):
            status = gateway.get_gateway_status()
    assert status["status"] == "DISABLED"
    assert status["status"] != "CONNECTED"
    assert status.get("ayat_holds_oauth_tokens") is False


def test_sensitive_invoke_requires_approval():
    from core.integrations import approvals, config, gateway

    with tempfile.TemporaryDirectory() as tmp:
        pending = Path(tmp) / "approvals.json"
        with mock.patch.object(approvals, "_PENDING_PATH", pending):
            with mock.patch.object(
                config,
                "get_settings",
                return_value={
                    **config.DEFAULTS,
                    "enabled": True,
                    "base_url": "http://127.0.0.1:9",
                    "api_key": "",
                    "allowed_pieces": [],
                },
            ):
                result = gateway.invoke_integration(
                    "slack",
                    "send_message",
                    {"text": "hello"},
                    webhook_url="http://127.0.0.1:9/api/v1/webhooks/fake",
                    approved=False,
                )
    assert result["ok"] is False
    assert result["status"] == "WAITING_APPROVAL"
    assert result.get("approval_id")


def test_approve_then_dispatch_posts_webhook():
    from core.integrations import approvals, config, gateway, http_client

    with tempfile.TemporaryDirectory() as tmp:
        pending = Path(tmp) / "approvals.json"
        with mock.patch.object(approvals, "_PENDING_PATH", pending):
            with mock.patch.object(
                config,
                "get_settings",
                return_value={
                    **config.DEFAULTS,
                    "enabled": True,
                    "base_url": "http://127.0.0.1:9",
                    "allowed_pieces": [],
                },
            ):
                req = gateway.invoke_integration(
                    "gmail",
                    "send_email",
                    {"to": "a@b.c"},
                    webhook_url="http://example.test/hook",
                    approved=False,
                )
                aid = req["approval_id"]
                with mock.patch.object(
                    http_client,
                    "post_webhook",
                    return_value={"ok": True, "status_code": 200, "data": {"accepted": True}},
                ) as posted:
                    out = gateway.resolve_approval(aid, approve=True, execute=True)
                assert out.get("ok") is True
                assert out.get("status") == "DISPATCHED"
                assert posted.called


def test_webhook_receiver_rejects_bad_secret():
    from core.integrations import config, gateway

    with mock.patch.object(
        config,
        "get_settings",
        return_value={**config.DEFAULTS, "enabled": True, "webhook_secret": "s3cret"},
    ):
        bad = gateway.receive_webhook({"event": "x"}, provided_secret="nope")
        good = gateway.receive_webhook({"event": "x", "title": "Ping"}, provided_secret="s3cret")
    assert bad["ok"] is False
    assert good["ok"] is True


def test_normalize_preserves_reachable_label():
    from core.ayat_store import get_conn, list_mcp_servers, normalize_mcp_statuses
    from core.integrations.mcp_bridge import MCP_SERVER_ID

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "ayat.db"
        conn = get_conn(db)
        conn.execute(
            "INSERT OR REPLACE INTO mcp_servers "
            "(id, name, transport, endpoint, command, enabled, status, tools_json, created_at) "
            "VALUES (?,?,?,?,?,?,?,?,?)",
            (
                MCP_SERVER_ID,
                "Activepieces Integrations MCP",
                "http",
                "http://localhost:8080/mcp/platform",
                "core.integrations.mcp_bridge",
                1,
                "REACHABLE",
                "[]",
                0,
            ),
        )
        conn.commit()
        conn.close()
        normalize_mcp_statuses(db)
        servers = list_mcp_servers(db)
        ap = next(s for s in servers if s["id"] == MCP_SERVER_ID)
        assert ap["status"] == "REACHABLE"
        assert ap["status"] != "CONNECTED"


def test_public_settings_never_expose_api_key():
    from core.integrations import config

    with mock.patch.object(
        config,
        "_load_raw",
        return_value={
            "enabled": True,
            "base_url": "http://localhost:8080",
            "api_key": "super-secret",
            "webhook_secret": "wh-secret",
        },
    ):
        with mock.patch("core.secretstore.reveal", side_effect=lambda v, n: v):
            pub = config.public_settings()
    assert pub.get("has_api_key") is True
    assert pub.get("ayat_holds_oauth_tokens") is False
    dumped = json.dumps(pub)
    assert "super-secret" not in dumped
    assert "wh-secret" not in dumped


if __name__ == "__main__":
    test_catalog_covers_requested_apps()
    print("PASS: catalog")
    test_status_classifier_never_returns_connected_from_health()
    print("PASS: classifier")
    test_disabled_gateway_snapshot_is_honest()
    print("PASS: disabled honest")
    test_sensitive_invoke_requires_approval()
    print("PASS: approval required")
    test_approve_then_dispatch_posts_webhook()
    print("PASS: approve dispatch")
    test_webhook_receiver_rejects_bad_secret()
    print("PASS: webhook secret")
    test_normalize_preserves_reachable_label()
    print("PASS: reachable preserved")
    test_public_settings_never_expose_api_key()
    print("PASS: public settings")
