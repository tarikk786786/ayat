#!/usr/bin/env python3
"""Minimal stdio MCP echo server for AYAT Phase D client-manager tests.

Speaks the Model Context Protocol over stdin/stdout. Exposes one tool:
`echo` — returns the provided message. No network, no secrets.
"""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("ayat-echo")


@mcp.tool()
def echo(message: str = "") -> str:
    """Echo a short message back unchanged."""
    text = (message or "").strip()
    if not text:
        return "AYAT echo: (empty)"
    return f"AYAT echo: {text[:500]}"


if __name__ == "__main__":
    mcp.run(transport="stdio")
