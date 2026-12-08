"""Registry of integration providers — Activepieces remains the primary flows gateway."""
from __future__ import annotations

from typing import Any

from core.integrations.providers import (
    activepieces_provider,
    composio,
    nango,
    open_connector,
)

_PROVIDERS: dict[str, Any] = {
    activepieces_provider.META["id"]: activepieces_provider,
    open_connector.META["id"]: open_connector,
    nango.META["id"]: nango,
    composio.META["id"]: composio,
}

PROVIDER_IDS = tuple(_PROVIDERS.keys())


def get_provider(provider_id: str):
    pid = (provider_id or "").strip().lower()
    if pid not in _PROVIDERS:
        raise KeyError(f"unknown_provider:{provider_id}")
    return _PROVIDERS[pid]


def list_provider_meta() -> list[dict[str, Any]]:
    out = []
    for mod in _PROVIDERS.values():
        meta = dict(mod.META)
        try:
            pub = mod.public_config()
            meta["enabled"] = bool(pub.get("enabled"))
            meta["status_hint"] = "configured" if pub.get("enabled") else "off"
        except Exception:
            meta["enabled"] = False
            meta["status_hint"] = "off"
        out.append(meta)
    return out


def probe_one(provider_id: str) -> dict[str, Any]:
    return get_provider(provider_id).probe()


def probe_all() -> dict[str, Any]:
    results = []
    for pid in PROVIDER_IDS:
        try:
            results.append(probe_one(pid))
        except Exception as e:
            results.append({"provider": pid, "status": "ERROR", "error": str(e)[:200]})
    return {
        "providers": results,
        "primary": "activepieces",
        "note": (
            "Activepieces is AYAT's primary flows/MCP integrations gateway. "
            "OpenConnector, Nango, and Composio are modular optional adapters. "
            "None are marked CONNECTED without a live MCP session."
        ),
    }


def save_provider_config(provider_id: str, **kwargs: Any) -> dict[str, Any]:
    return get_provider(provider_id).save_config(**kwargs)


def dashboard_bundle() -> dict[str, Any]:
    """Unified dashboard payload: Activepieces detail + sibling provider probes."""
    from core.integrations import gateway as ap_gateway

    ap_dash = ap_gateway.dashboard_snapshot()
    others = []
    for pid in PROVIDER_IDS:
        if pid == "activepieces":
            continue
        try:
            others.append(probe_one(pid))
        except Exception as e:
            others.append({"provider": pid, "status": "ERROR", "error": str(e)[:200]})
    return {
        **ap_dash,
        "provider_registry": list_provider_meta(),
        "providers": [
            {
                "provider": "activepieces",
                "status": (ap_dash.get("gateway") or {}).get("status"),
                **((ap_dash.get("gateway") or {})),
                "meta": activepieces_provider.META,
            },
            *others,
        ],
        "selection_guide": {
            "activepieces": "Flows, webhooks, piece connections, built-in MCP — recommended primary",
            "open_connector": "Open-source actions/auth gateway with MCP/SDK/HTTP/OpenAPI",
            "nango": "OAuth/token management, syncs, actions, optional Management MCP",
            "composio": "Managed toolkits + hosted MCP via open SDK — not a fully OSS runtime",
        },
    }
