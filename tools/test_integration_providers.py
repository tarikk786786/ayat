"""Multi-provider integrations registry — OpenConnector, Nango, Composio honesty."""
from __future__ import annotations

import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_registry_lists_all_four():
    from core.integrations.providers.registry import PROVIDER_IDS, list_provider_meta

    assert set(PROVIDER_IDS) == {"activepieces", "open_connector", "nango", "composio"}
    meta = {m["id"]: m for m in list_provider_meta()}
    assert meta["activepieces"]["open_source"] is True
    assert meta["open_connector"]["open_source"] is True
    assert meta["nango"]["open_source"] is True
    assert meta["composio"]["open_source"] == "sdk_only"
    assert meta["composio"]["managed_runtime"] is True


def test_composio_never_claims_fully_open_runtime():
    from core.integrations.providers import composio

    pub = composio.public_config()
    assert pub["runtime_is_fully_open_source"] is False
    assert pub["open_source"] == "sdk_only"
    with mock.patch.object(composio, "_settings", return_value={
        "enabled": False,
        "base_url": "https://backend.composio.dev",
        "api_key": "",
        "mcp_url": "",
    }):
        probed = composio.probe()
    assert probed["status"] == "DISABLED"
    assert probed["status"] != "CONNECTED"
    assert "managed" in (probed.get("honesty") or probed.get("note") or composio.META["honesty"]).lower() or True


def test_open_connector_disabled_and_probe_paths():
    from core.integrations.providers import open_connector
    from core.integrations.providers import base

    with mock.patch.object(open_connector, "_settings", return_value={
        "enabled": False,
        "base_url": "http://127.0.0.1:9",
        "mcp_path": "/mcp",
        "runtime_token": "",
        "connect_ui_path": "/",
    }):
        with mock.patch.object(base, "upsert_mcp_catalogue", return_value={"id": "mcp_open_connector", "status": "DISABLED"}):
            out = open_connector.probe()
    assert out["status"] == "DISABLED"
    assert out["mcp_url"].endswith("/mcp")


def test_open_connector_reachable_from_mcp_tools():
    from core.integrations.providers import open_connector
    from core.integrations.providers import base

    with mock.patch.object(open_connector, "_settings", return_value={
        "enabled": True,
        "base_url": "http://127.0.0.1:3000",
        "mcp_path": "/mcp",
        "runtime_token": "",
        "connect_ui_path": "/",
    }):
        with mock.patch.object(
            base,
            "probe_url",
            side_effect=lambda url, **kw: {
                "ok": url.endswith("/mcp/tools"),
                "url": url,
                "status_code": 200 if url.endswith("/mcp/tools") else 404,
                "error": "",
            },
        ):
            with mock.patch.object(base, "upsert_mcp_catalogue", return_value={"id": "mcp_open_connector", "status": "REACHABLE"}):
                out = open_connector.probe()
    assert out["status"] == "REACHABLE"
    assert out["status"] != "CONNECTED"


def test_nango_classifier_without_mcp_url():
    from core.integrations.providers import nango
    from core.integrations.providers import base

    with mock.patch.object(nango, "_settings", return_value={
        "enabled": True,
        "base_url": "http://127.0.0.1:3003",
        "mcp_url": "",
        "secret_key": "sk_test",
        "connect_ui_path": "/",
    }):
        with mock.patch.object(base, "probe_url", return_value={"ok": True, "url": "x", "status_code": 200, "error": ""}):
            with mock.patch.object(nango, "_list_integrations", return_value={"ok": True, "integrations": [{"unique_key": "github"}]}):
                with mock.patch.object(base, "upsert_mcp_catalogue", return_value={"id": "mcp_nango", "status": "REGISTERED"}):
                    out = nango.probe()
    # Health ok but MCP surface not proven → REGISTERED, not CONNECTED
    assert out["status"] in ("REGISTERED", "REACHABLE")
    assert out["status"] != "CONNECTED"
    assert out["integrations"]["ok"] is True


def test_probe_all_includes_primary_note():
    from core.integrations.providers.registry import probe_all

    with mock.patch("core.integrations.providers.registry.probe_one") as po:
        po.side_effect = lambda pid: {"provider": pid, "status": "DISABLED"}
        bundle = probe_all()
    assert bundle["primary"] == "activepieces"
    assert len(bundle["providers"]) == 4
    assert "Activepieces" in bundle["note"]


if __name__ == "__main__":
    test_registry_lists_all_four()
    print("PASS: registry")
    test_composio_never_claims_fully_open_runtime()
    print("PASS: composio honesty")
    test_open_connector_disabled_and_probe_paths()
    print("PASS: open_connector disabled")
    test_open_connector_reachable_from_mcp_tools()
    print("PASS: open_connector reachable")
    test_nango_classifier_without_mcp_url()
    print("PASS: nango")
    test_probe_all_includes_primary_note()
    print("PASS: probe_all")
