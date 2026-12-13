"""AYAT MCP runtime — protocol client manager for registered stdio servers."""

from core.mcp.client_manager import (
    McpClientManager,
    get_mcp_manager,
    mcp_sdk_available,
)

__all__ = ["McpClientManager", "get_mcp_manager", "mcp_sdk_available"]
