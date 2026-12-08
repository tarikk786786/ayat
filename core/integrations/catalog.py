"""Curated Activepieces piece families AYAT surfaces in the dashboard.

These are discovery labels only. A piece is never marked CONNECTED here —
connection state comes from a live Activepieces API response (or stays
NOT_IN_ACTIVEPIECES / UNKNOWN when the instance is unreachable).
"""
from __future__ import annotations

from typing import Any

# pieceName values match Activepieces npm package names where known.
CURATED_PIECES: list[dict[str, Any]] = [
    {
        "id": "whatsapp",
        "display_name": "WhatsApp Business",
        "piece_name": "@activepieces/piece-whatsapp",
        "auth": "API_KEY / Meta Business",
        "sensitive": True,
        "risk": "send_message",
        "docs": "https://www.activepieces.com/pieces/whatsapp",
        "credentials_hint": "Meta WhatsApp Business Cloud API token + phone number id (configured in Activepieces Connections)",
    },
    {
        "id": "gmail",
        "display_name": "Gmail",
        "piece_name": "@activepieces/piece-gmail",
        "auth": "OAUTH2",
        "sensitive": True,
        "risk": "send_email",
        "docs": "https://www.activepieces.com/pieces/gmail",
        "credentials_hint": "Google OAuth client in Activepieces; scopes limited to mail send/read as needed",
    },
    {
        "id": "google_sheets",
        "display_name": "Google Sheets",
        "piece_name": "@activepieces/piece-google-sheets",
        "auth": "OAUTH2",
        "sensitive": False,
        "risk": "read_write_sheets",
        "docs": "https://www.activepieces.com/pieces/google-sheets",
        "credentials_hint": "Google Workspace OAuth via Activepieces",
    },
    {
        "id": "google_drive",
        "display_name": "Google Drive",
        "piece_name": "@activepieces/piece-google-drive",
        "auth": "OAUTH2",
        "sensitive": True,
        "risk": "file_access",
        "docs": "https://www.activepieces.com/pieces/google-drive",
        "credentials_hint": "Google OAuth with least Drive scopes",
    },
    {
        "id": "telegram",
        "display_name": "Telegram",
        "piece_name": "@activepieces/piece-telegram-bot",
        "auth": "SECRET_TEXT",
        "sensitive": True,
        "risk": "send_message",
        "docs": "https://www.activepieces.com/pieces/telegram",
        "credentials_hint": "BotFather token stored only in Activepieces",
    },
    {
        "id": "github",
        "display_name": "GitHub",
        "piece_name": "@activepieces/piece-github",
        "auth": "OAUTH2 / PAT",
        "sensitive": True,
        "risk": "repo_write",
        "docs": "https://www.activepieces.com/pieces/github",
        "credentials_hint": "GitHub OAuth app or fine-grained PAT in Activepieces",
    },
    {
        "id": "slack",
        "display_name": "Slack",
        "piece_name": "@activepieces/piece-slack",
        "auth": "OAUTH2",
        "sensitive": True,
        "risk": "send_message",
        "docs": "https://www.activepieces.com/pieces/slack",
        "credentials_hint": "Slack app OAuth (chat:write minimum)",
    },
    {
        "id": "notion",
        "display_name": "Notion",
        "piece_name": "@activepieces/piece-notion",
        "auth": "OAUTH2 / SECRET_TEXT",
        "sensitive": False,
        "risk": "workspace_write",
        "docs": "https://www.activepieces.com/pieces/notion",
        "credentials_hint": "Notion integration token or OAuth in Activepieces",
    },
    {
        "id": "discord",
        "display_name": "Discord",
        "piece_name": "@activepieces/piece-discord",
        "auth": "SECRET_TEXT",
        "sensitive": True,
        "risk": "send_message",
        "docs": "https://www.activepieces.com/pieces/discord",
        "credentials_hint": "Discord bot token in Activepieces",
    },
    {
        "id": "http",
        "display_name": "HTTP / Webhooks",
        "piece_name": "@activepieces/piece-http",
        "auth": "NO_AUTH",
        "sensitive": True,
        "risk": "arbitrary_http",
        "docs": "https://www.activepieces.com/pieces/http",
        "credentials_hint": "No stored secret; outbound URL must be allow-listed in flows",
    },
]

SENSITIVE_ACTION_HINTS = (
    "send",
    "delete",
    "remove",
    "publish",
    "create_issue",
    "post",
    "message",
    "email",
    "upload",
    "write",
    "wipe",
    "revoke",
)


def piece_by_id(piece_id: str) -> dict[str, Any] | None:
    pid = (piece_id or "").strip().lower()
    for p in CURATED_PIECES:
        if p["id"] == pid or p["piece_name"] == piece_id:
            return dict(p)
    return None


def is_sensitive_tool(tool_name: str, piece_id: str = "") -> bool:
    name = f"{tool_name} {piece_id}".lower()
    meta = piece_by_id(piece_id) if piece_id else None
    if meta and meta.get("sensitive"):
        return True
    return any(h in name for h in SENSITIVE_ACTION_HINTS)
