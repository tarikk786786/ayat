"""AYAT MCP runtime — central FastMCP 4 gateway & external MCP client manager."""

from core.mcp.client_manager import (
    McpClientManager,
    get_mcp_manager,
    mcp_sdk_available,
)
from core.mcp.gateway import (
    AyatFastMcpGateway,
    GatewayCallContext,
    get_gateway,
)

__all__ = [
    "AyatFastMcpGateway",
    "GatewayCallContext",
    "McpClientManager",
    "get_gateway",
    "get_mcp_manager",
    "mcp_sdk_available",
]
