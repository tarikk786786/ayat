"""AYAT Integrations Gateway — Activepieces as the central integrations hub.

Preserves AYAT brain/memory/voice. Does not invent CONNECTED statuses or
duplicate per-app OAuth inside AYAT; credentials live in self-hosted
Activepieces and are referenced here by piece id + connection metadata only.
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

__all__ = [
    "dashboard_snapshot",
    "get_gateway_status",
    "invoke_integration",
    "list_pending_approvals",
    "probe_and_sync",
    "receive_webhook",
    "resolve_approval",
    "save_gateway_config",
]
