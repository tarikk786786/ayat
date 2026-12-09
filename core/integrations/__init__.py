"""AYAT Integrations Gateway — Activepieces primary + modular provider adapters.

Preserves AYAT brain/memory/voice. Does not invent CONNECTED statuses or
duplicate per-app OAuth inside AYAT. Optional adapters: OpenConnector, Nango,
Composio (SDK-open / managed runtime — labeled honestly).
"""
from __future__ import annotations

from core.integrations.gateway import (
    dashboard_snapshot,
    get_gateway_status,
    invoke_integration,
    list_pending_approvals,
    probe_and_sync,
    receive_webhook,
    resolve_approval,
    save_gateway_config,
)
from core.integrations.providers.registry import (
    dashboard_bundle,
    list_provider_meta,
    probe_all,
    probe_one,
    save_provider_config,
)

__all__ = [
    "dashboard_bundle",
    "dashboard_snapshot",
    "get_gateway_status",
    "invoke_integration",
    "list_pending_approvals",
    "list_provider_meta",
    "probe_all",
    "probe_and_sync",
    "probe_one",
    "receive_webhook",
    "resolve_approval",
    "save_gateway_config",
    "save_provider_config",
]
